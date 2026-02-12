<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Models\Permission;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class PermissionController extends Controller
{
    /**
     * Получить список разрешений с пагинацией
     */
    public function index(Request $request): JsonResponse
    {
        $query = Permission::query();

        // Фильтр по tenant_id
        if ($tenantId = $request->query('tenant_id')) {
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

        $permissions = collect($paginated->items())->map(fn($p) => $this->formatPermission($p));

        return response()->json([
            'success' => true,
            'data' => $permissions,
            'meta' => [
                'current_page' => $paginated->currentPage(),
                'last_page' => $paginated->lastPage(),
                'per_page' => $paginated->perPage(),
                'total' => $paginated->total(),
            ],
        ]);
    }

    /**
     * Получить разрешение по ID
     */
    public function show(int $id): JsonResponse
    {
        $permission = Permission::findOrFail($id);

        return response()->json([
            'success' => true,
            'data' => $this->formatPermission($permission),
        ]);
    }

    /**
     * Создать разрешение
     */
    public function store(Request $request): JsonResponse
    {
        $validated = $request->validate([
            'name' => 'required|string|max:255',
            'guard_name' => 'sometimes|string|max:255',
            'tenant_id' => 'nullable|exists:tenants,id',
        ]);

        $permission = Permission::create([
            'name' => $validated['name'],
            'guard_name' => $validated['guard_name'] ?? 'web',
            'tenant_id' => $validated['tenant_id'] ?? null,
        ]);

        return response()->json([
            'success' => true,
            'data' => $this->formatPermission($permission),
        ], 201);
    }

    /**
     * Обновить разрешение
     */
    public function update(Request $request, int $id): JsonResponse
    {
        $permission = Permission::findOrFail($id);

        $validated = $request->validate([
            'name' => 'sometimes|required|string|max:255',
            'guard_name' => 'sometimes|string|max:255',
            'tenant_id' => 'nullable|exists:tenants,id',
        ]);

        $permission->update($validated);

        return response()->json([
            'success' => true,
            'data' => $this->formatPermission($permission),
        ]);
    }

    /**
     * Удалить разрешение
     */
    public function destroy(int $id): JsonResponse
    {
        $permission = Permission::findOrFail($id);
        $permission->delete();

        return response()->json([
            'success' => true,
            'message' => 'Разрешение удалено',
        ]);
    }

    /**
     * Форматировать разрешение для ответа
     */
    private function formatPermission(Permission $permission): array
    {
        return [
            'id' => $permission->id,
            'name' => $permission->name,
            'guard_name' => $permission->guard_name,
            'tenant_id' => $permission->tenant_id,
            'tenant' => $permission->tenant ? [
                'id' => $permission->tenant->id,
                'name' => $permission->tenant->name,
            ] : null,
            'created_at' => $permission->created_at?->toISOString(),
        ];
    }
}
