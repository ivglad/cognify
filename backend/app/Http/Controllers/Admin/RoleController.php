<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Models\Role;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class RoleController extends Controller
{
    /**
     * Получить список ролей с пагинацией
     */
    public function index(Request $request): JsonResponse
    {
        $query = Role::query()->with('permissions')->withCount('permissions');

        // Фильтр по tenant_id
        if ($tenantId = $request->query('tenant_id')) {
            $query->where('tenant_id', $tenantId);
        }

        // Поиск
        if ($search = $request->query('search')) {
            $query->where('name', 'like', "%{$search}%");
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
    public function show(int $id): JsonResponse
    {
        $role = Role::with('permissions')->withCount('permissions')->findOrFail($id);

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
        $validated = $request->validate([
            'name' => 'required|string|max:255',
            'guard_name' => 'sometimes|string|max:255',
            'tenant_id' => 'nullable|exists:tenants,id',
            'permissions' => 'nullable|array',
            'permissions.*' => 'exists:permissions,id',
        ]);

        $role = Role::create([
            'name' => $validated['name'],
            'guard_name' => $validated['guard_name'] ?? 'web',
            'tenant_id' => $validated['tenant_id'] ?? null,
        ]);

        if (!empty($validated['permissions'])) {
            $role->permissions()->sync($validated['permissions']);
        }

        $role->load('permissions');
        $role->loadCount('permissions');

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

        $validated = $request->validate([
            'name' => 'sometimes|required|string|max:255',
            'guard_name' => 'sometimes|string|max:255',
            'tenant_id' => 'nullable|exists:tenants,id',
            'permissions' => 'nullable|array',
            'permissions.*' => 'exists:permissions,id',
        ]);

        $role->update(collect($validated)->except('permissions')->toArray());

        if (isset($validated['permissions'])) {
            $role->permissions()->sync($validated['permissions']);
        }

        $role->load('permissions');
        $role->loadCount('permissions');

        return response()->json([
            'success' => true,
            'data' => $this->formatRole($role),
        ]);
    }

    /**
     * Удалить роль
     */
    public function destroy(int $id): JsonResponse
    {
        $role = Role::findOrFail($id);
        $role->delete();

        return response()->json([
            'success' => true,
            'message' => 'Роль удалена',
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
            'created_at' => $role->created_at?->toISOString(),
        ];
    }
}
