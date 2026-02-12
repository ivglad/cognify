<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Models\Role;
use App\Models\User;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class RoleController extends Controller
{
    /**
     * Получить список ролей с пагинацией
     */
    public function index(Request $request): JsonResponse
    {
        $query = Role::query()->with('permissions')->withCount(['permissions', 'users']);

        // Изоляция данных по организации
        $currentUser = $request->user();
        if (!$currentUser->is_super_admin) {
            $query->where(function ($q) use ($currentUser) {
                $q->where('tenant_id', $currentUser->tenant_id)
                  ->orWhereNull('tenant_id');
            });
        } elseif ($tenantId = $request->query('tenant_id')) {
            $query->where('tenant_id', $tenantId);
        }

        // Поиск
        if ($search = $request->query('search')) {
            $query->where('name', 'ilike', "%{$search}%");
        }

        // Сортировка
        $sort = $request->query('sort', '-created_at');
        $direction = str_starts_with($sort, '-') ? 'desc' : 'asc';
        $column = ltrim($sort, '-');

        $allowedSorts = ['name', 'created_at'];
        if (in_array($column, $allowedSorts)) {
            $query->orderBy($column, $direction);
        }

        $perPage = min((int) $request->query('per_page', 15), 100);
        $paginated = $query->paginate($perPage);

        $roles = collect($paginated->items())->map(fn($role) => $this->formatRole($role));

        return response()->json([
            'success' => true,
            'data' => $roles,
            'meta' => [
                'current_page' => $paginated->currentPage(),
                'last_page' => $paginated->lastPage(),
                'per_page' => $paginated->perPage(),
                'total' => $paginated->total(),
            ],
        ]);
    }

    /**
     * Получить роль по ID
     */
    public function show(Request $request, int $id): JsonResponse
    {
        $role = Role::with(['permissions', 'users'])->withCount(['permissions', 'users'])->findOrFail($id);

        // Изоляция данных по организации
        $currentUser = $request->user();
        if (!$currentUser->is_super_admin && $role->tenant_id !== null && $role->tenant_id !== $currentUser->tenant_id) {
            abort(403, 'Нет доступа');
        }

        return response()->json([
            'success' => true,
            'data' => $this->formatRole($role),
        ]);
    }

    /**
     * Создать роль
     */
    public function store(Request $request): JsonResponse
    {
        $currentUser = $request->user();

        $validated = $request->validate([
            'name' => 'required|string|max:255',
            'guard_name' => 'sometimes|string|max:255',
            'tenant_id' => 'nullable|exists:tenants,id',
            'permissions' => 'nullable|array',
            'permissions.*' => 'exists:permissions,id',
            'users' => 'nullable|array',
            'users.*' => 'exists:users,id',
        ]);

        // Не-SuperAdmin создаёт роли только в своей организации
        $tenantId = $currentUser->is_super_admin
            ? ($validated['tenant_id'] ?? null)
            : $currentUser->tenant_id;

        $role = Role::create([
            'name' => $validated['name'],
            'guard_name' => $validated['guard_name'] ?? 'web',
            'tenant_id' => $tenantId,
        ]);

        if (!empty($validated['permissions'])) {
            $role->permissions()->sync($validated['permissions']);
        }

        if (isset($validated['users'])) {
            $teamKey = config('permission.column_names.team_foreign_key') ?? 'tenant_id';
            $role->users()->syncWithPivotValues($validated['users'], [$teamKey => $tenantId]);
        }

        $role->load(['permissions', 'users']);
        $role->loadCount(['permissions', 'users']);

        return response()->json([
            'success' => true,
            'data' => $this->formatRole($role),
        ], 201);
    }

    /**
     * Обновить роль
     */
    public function update(Request $request, int $id): JsonResponse
    {
        $role = Role::findOrFail($id);

        // Изоляция данных по организации
        $currentUser = $request->user();
        if (!$currentUser->is_super_admin && $role->tenant_id !== null && $role->tenant_id !== $currentUser->tenant_id) {
            abort(403, 'Нет доступа');
        }

        $validated = $request->validate([
            'name' => 'sometimes|required|string|max:255',
            'guard_name' => 'sometimes|string|max:255',
            'tenant_id' => 'nullable|exists:tenants,id',
            'permissions' => 'nullable|array',
            'permissions.*' => 'exists:permissions,id',
            'users' => 'nullable|array',
            'users.*' => 'exists:users,id',
        ]);

        $role->update(collect($validated)->except(['permissions', 'users'])->toArray());

        if (isset($validated['permissions'])) {
            $role->permissions()->sync($validated['permissions']);
        }

        if (isset($validated['users'])) {
            $teamKey = config('permission.column_names.team_foreign_key') ?? 'tenant_id';
            $role->users()->syncWithPivotValues($validated['users'], [$teamKey => $role->tenant_id]);
        }

        $role->load(['permissions', 'users']);
        $role->loadCount(['permissions', 'users']);

        return response()->json([
            'success' => true,
            'data' => $this->formatRole($role),
        ]);
    }

    /**
     * Удалить роль
     */
    public function destroy(Request $request, int $id): JsonResponse
    {
        $role = Role::findOrFail($id);

        // Системные роли нельзя удалять
        if (in_array(mb_strtolower($role->name), ['админ', 'пользователь'])) {
            abort(403, 'Системную роль нельзя удалить');
        }

        // Изоляция данных по организации
        $currentUser = $request->user();
        if (!$currentUser->is_super_admin && $role->tenant_id !== null && $role->tenant_id !== $currentUser->tenant_id) {
            abort(403, 'Нет доступа');
        }

        // Переводим пользователей в роль 'user' перед удалением
        $users = $role->users()->get();
        if ($users->isNotEmpty()) {
            $userRole = Role::where('name', 'пользователь')
                ->where('tenant_id', $role->tenant_id)
                ->first();

            if ($userRole) {
                $teamKey = config('permission.column_names.team_foreign_key') ?? 'tenant_id';
                foreach ($users as $user) {
                    $user->roles()->attach($userRole->id, [
                        'model_type' => get_class($user),
                        $teamKey => $role->tenant_id,
                    ]);
                }
            }
        }

        $role->delete();

        return response()->json([
            'success' => true,
            'message' => 'Роль удалена',
        ]);
    }

    /**
     * Получить доступных пользователей для назначения роли
     */
    public function availableUsers(Request $request): JsonResponse
    {
        $query = User::query()->select(['id', 'name', 'email']);
        $currentUser = $request->user();

        // Изоляция пользователей по организации
        if (!$currentUser->is_super_admin) {
            $query->where('tenant_id', $currentUser->tenant_id);
        } elseif ($tenantId = $request->query('tenant_id')) {
            $query->where('tenant_id', $tenantId);
        }

        $users = $query->orderBy('name')->get();

        return response()->json([
            'success' => true,
            'data' => $users,
        ]);
    }

    /**
     * Форматировать роль для ответа
     */
    private function formatRole(Role $role): array
    {
        return [
            'id' => $role->id,
            'name' => $role->name,
            'guard_name' => $role->guard_name,
            'tenant_id' => $role->tenant_id,
            'tenant' => $role->tenant ? [
                'id' => $role->tenant->id,
                'name' => $role->tenant->name,
            ] : null,
            'permissions' => $role->permissions->map(fn($p) => [
                'id' => $p->id,
                'name' => $p->name,
            ]),
            'permissions_count' => $role->permissions_count ?? $role->permissions->count(),
            'users' => $role->relationLoaded('users')
                ? $role->users->map(fn($u) => [
                    'id' => $u->id,
                    'name' => $u->name,
                    'email' => $u->email,
                ])
                : [],
            'users_count' => $role->users_count ?? ($role->relationLoaded('users') ? $role->users->count() : 0),
            'created_at' => $role->created_at?->toISOString(),
        ];
    }
}
