<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Models\Role;
use App\Models\User;
use App\Services\TenantAccessService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Hash;

class UserController extends Controller
{
    public function __construct(
        private readonly TenantAccessService $tenantAccessService,
    ) {}

    /**
     * Получить список пользователей с пагинацией
     */
    public function index(Request $request): JsonResponse
    {
        $query = User::query()->with(['tenant', 'roles']);

        // Изоляция данных по организации
        $currentUser = $request->user();
        if (!$currentUser->is_super_admin) {
            $query->where('tenant_id', $currentUser->tenant_id);
        } elseif ($tenantId = $request->query('tenant_id')) {
            $query->where('tenant_id', $tenantId);
        }

        // Поиск
        if ($search = $request->query('search')) {
            $query->where(function ($q) use ($search) {
                $q->where('name', 'ilike', "%{$search}%")
                  ->orWhere('email', 'ilike', "%{$search}%");
            });
        }

        // Сортировка
        $sort = $request->query('sort', '-created_at');
        $direction = str_starts_with($sort, '-') ? 'desc' : 'asc';
        $column = ltrim($sort, '-');

        $allowedSorts = ['name', 'email', 'is_approved', 'created_at'];
        if (in_array($column, $allowedSorts)) {
            $query->orderBy($column, $direction);
        }

        $perPage = min((int) $request->query('per_page', 15), 100);
        $paginated = $query->paginate($perPage);

        $users = collect($paginated->items())->map(function ($user) {
            return $this->formatUser($user);
        });

        return response()->json([
            'success' => true,
            'data' => $users,
            'meta' => [
                'current_page' => $paginated->currentPage(),
                'last_page' => $paginated->lastPage(),
                'per_page' => $paginated->perPage(),
                'total' => $paginated->total(),
            ],
        ]);
    }

    /**
     * Получить пользователя по ID
     */
    public function show(Request $request, int $id): JsonResponse
    {
        $user = User::with(['tenant', 'roles'])->findOrFail($id);

        // Изоляция данных по организации
        $currentUser = $request->user();
        if (!$currentUser->is_super_admin && $user->tenant_id !== $currentUser->tenant_id) {
            abort(403, 'Нет доступа');
        }

        return response()->json([
            'success' => true,
            'data' => $this->formatUser($user),
        ]);
    }

    /**
     * Создать пользователя
     */
    public function store(Request $request): JsonResponse
    {
        $currentUser = $request->user();

        $validated = $request->validate([
            'name' => 'required|string|max:255',
            'email' => 'required|email|unique:users,email',
            'password' => 'required|string|min:6',
            'tenant_id' => 'nullable|exists:tenants,id',
            'roles' => 'nullable|array',
            'roles.*' => 'exists:roles,id',
            'is_approved' => 'boolean',
            'is_super_admin' => 'boolean',
        ]);

        // Не-SuperAdmin создаёт пользователей только в своей организации
        $tenantId = $currentUser->is_super_admin
            ? ($validated['tenant_id'] ?? null)
            : $currentUser->tenant_id;

        if ($tenantId) {
            $this->tenantAccessService->assertCanCreateUser((int) $tenantId);
        }

        $user = User::create([
            'name' => $validated['name'],
            'email' => $validated['email'],
            'password' => Hash::make($validated['password']),
            'tenant_id' => $tenantId,
            'is_approved' => $validated['is_approved'] ?? false,
            'is_super_admin' => $currentUser->is_super_admin ? ($validated['is_super_admin'] ?? false) : false,
        ]);

        if (!empty($validated['roles'])) {
            $user->roles()->sync($validated['roles']);
        }

        $user->load(['tenant', 'roles']);

        return response()->json([
            'success' => true,
            'data' => $this->formatUser($user),
        ], 201);
    }

    /**
     * Обновить пользователя
     */
    public function update(Request $request, int $id): JsonResponse
    {
        $user = User::findOrFail($id);

        // Изоляция данных по организации
        $currentUser = $request->user();
        if (!$currentUser->is_super_admin && $user->tenant_id !== $currentUser->tenant_id) {
            abort(403, 'Нет доступа');
        }

        $validated = $request->validate([
            'name' => 'sometimes|required|string|max:255',
            'email' => 'sometimes|required|email|unique:users,email,' . $id,
            'password' => 'sometimes|nullable|string|min:6',
            'tenant_id' => 'nullable|exists:tenants,id',
            'roles' => 'nullable|array',
            'roles.*' => 'exists:roles,id',
            'is_approved' => 'boolean',
            'is_super_admin' => 'boolean',
        ]);

        $updateData = collect($validated)->except(['password', 'roles'])->toArray();

        if (!empty($validated['password'])) {
            $updateData['password'] = Hash::make($validated['password']);
        }

        $user->update($updateData);

        if (isset($validated['roles'])) {
            $user->roles()->sync($validated['roles']);
        }

        $user->load(['tenant', 'roles']);

        return response()->json([
            'success' => true,
            'data' => $this->formatUser($user),
        ]);
    }

    /**
     * Удалить пользователя
     */
    public function destroy(Request $request, int $id): JsonResponse
    {
        $user = User::findOrFail($id);

        // Изоляция данных по организации
        $currentUser = $request->user();
        if (!$currentUser->is_super_admin && $user->tenant_id !== $currentUser->tenant_id) {
            abort(403, 'Нет доступа');
        }

        $user->delete();

        return response()->json([
            'success' => true,
            'message' => 'Пользователь удалён',
        ]);
    }

    /**
     * Получить доступные роли
     */
    public function roles(Request $request): JsonResponse
    {
        $query = Role::query()
            ->with('tenant:id,name')
            ->where('guard_name', 'web');
        $currentUser = $request->user();

        // Изоляция ролей по организации
        if (!$currentUser->is_super_admin) {
            $query->where('tenant_id', $currentUser->tenant_id);
        } elseif ($tenantId = $request->query('tenant_id')) {
            $query->where('tenant_id', $tenantId);
        } else {
            // Для super admin в селекте документов показываем только tenant-роли.
            $query->whereNotNull('tenant_id');
        }

        // Исключаем legacy-роли без валидной связанной организации.
        $query->whereHas('tenant');

        $roles = $query
            ->orderBy('name')
            ->get()
            ->map(fn (Role $role) => [
                'id' => $role->id,
                'name' => $role->name,
                'tenant_id' => $role->tenant_id,
                'tenant_name' => $role->tenant?->name,
            ]);

        return response()->json([
            'success' => true,
            'data' => $roles,
        ]);
    }

    /**
     * Форматировать пользователя для ответа
     */
    private function formatUser(User $user): array
    {
        // Проверяем, является ли пользователь администратором организации
        $isOrgAdmin = false;
        if ($user->tenant_id) {
            $permissionRegistrar = app(\Spatie\Permission\PermissionRegistrar::class);
            $previousTeamId = $permissionRegistrar->getPermissionsTeamId();
            try {
                $permissionRegistrar->setPermissionsTeamId($user->tenant_id);
                $isOrgAdmin = $user->hasRole('админ');
            } finally {
                $permissionRegistrar->setPermissionsTeamId($previousTeamId);
            }
        }

        return [
            'id' => $user->id,
            'name' => $user->name,
            'email' => $user->email,
            'tenant_id' => $user->tenant_id,
            'tenant' => $user->tenant ? [
                'id' => $user->tenant->id,
                'name' => $user->tenant->name,
                'slug' => $user->tenant->slug,
            ] : null,
            'is_super_admin' => $user->is_super_admin ?? false,
            'is_org_admin' => $isOrgAdmin,
            'is_approved' => $user->is_approved ?? false,
            'telegram_id' => $user->telegram_id,
            'telegram_data' => $user->telegram_data,
            'roles' => $user->roles->map(fn($r) => ['id' => $r->id, 'name' => $r->name]),
            'permissions' => $user->getAllPermissions()->pluck('name'),
            'email_verified_at' => $user->email_verified_at,
            'created_at' => $user->created_at?->toISOString(),
        ];
    }
}
