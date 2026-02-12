<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Models\Tenant;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class TenantController extends Controller
{
    /**
     * Получить список организаций с пагинацией
     */
    public function index(Request $request): JsonResponse
    {
        $query = Tenant::query()->withCount('users');

        // Поиск
        if ($search = $request->query('search')) {
            $query->where(function ($q) use ($search) {
                $q->where('name', 'ilike', "%{$search}%")
                  ->orWhere('slug', 'ilike', "%{$search}%");
            });
        }

        // Сортировка
        $sort = $request->query('sort', '-created_at');
        $direction = str_starts_with($sort, '-') ? 'desc' : 'asc';
        $column = ltrim($sort, '-');
        
        $allowedSorts = ['name', 'slug', 'is_active', 'created_at', 'users_count'];
        if (in_array($column, $allowedSorts)) {
            $query->orderBy($column, $direction);
        }

        $perPage = min((int) $request->query('per_page', 15), 100);
        $paginated = $query->paginate($perPage);

        return response()->json([
            'success' => true,
            'data' => $paginated->items(),
            'meta' => [
                'current_page' => $paginated->currentPage(),
                'last_page' => $paginated->lastPage(),
                'per_page' => $paginated->perPage(),
                'total' => $paginated->total(),
            ],
        ]);
    }

    /**
     * Получить организацию по ID
     */
    public function show(int $id): JsonResponse
    {
        $tenant = Tenant::withCount('users')->findOrFail($id);

        return response()->json([
            'success' => true,
            'data' => $tenant,
        ]);
    }

    /**
     * Создать организацию
     */
    public function store(Request $request): JsonResponse
    {
        $validated = $request->validate([
            'name' => 'required|string|max:255',
            'slug' => 'required|string|max:255|unique:tenants,slug',
            'is_active' => 'boolean',
        ]);

        $tenant = Tenant::create($validated);
        $tenant->loadCount('users');

        return response()->json([
            'success' => true,
            'data' => $tenant,
        ], 201);
    }

    /**
     * Обновить организацию
     */
    public function update(Request $request, int $id): JsonResponse
    {
        $tenant = Tenant::findOrFail($id);

        $validated = $request->validate([
            'name' => 'sometimes|required|string|max:255',
            'slug' => 'sometimes|required|string|max:255|unique:tenants,slug,' . $id,
            'is_active' => 'boolean',
        ]);

        $tenant->update($validated);
        $tenant->loadCount('users');

        return response()->json([
            'success' => true,
            'data' => $tenant,
        ]);
    }

    /**
     * Удалить организацию
     */
    public function destroy(int $id): JsonResponse
    {
        $tenant = Tenant::findOrFail($id);
        $tenant->delete();

        return response()->json([
            'success' => true,
            'message' => 'Организация удалена',
        ]);
    }
}
