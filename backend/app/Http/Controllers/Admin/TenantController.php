<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Models\Tenant;
use App\Services\TenantAccessService;
use Illuminate\Support\Collection;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class TenantController extends Controller
{
    public function __construct(
        private readonly TenantAccessService $tenantAccessService,
    ) {}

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

        if ($accessType = $request->query('access_type')) {
            $query->where('access_type', $accessType);
        }

        if ($accessStatus = $request->query('access_status')) {
            $query->where('access_status', $accessStatus);
        }

        // Сортировка
        $sort = $request->query('sort', '-created_at');
        $direction = str_starts_with($sort, '-') ? 'desc' : 'asc';
        $column = ltrim($sort, '-');
        
        $allowedSorts = [
            'name',
            'slug',
            'is_active',
            'created_at',
            'users_count',
            'access_type',
            'access_status',
            'access_expires_at',
        ];
        if (in_array($column, $allowedSorts)) {
            $query->orderBy($column, $direction);
        }

        $perPage = min((int) $request->query('per_page', 15), 100);
        $paginated = $query->paginate($perPage);

        $data = $this->formatTenants(collect($paginated->items()));

        return response()->json([
            'success' => true,
            'data' => $data,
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
            'data' => $this->formatTenant($tenant),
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
            'access_type' => 'nullable|string|in:regular,demo',
            'access_status' => 'nullable|string|in:active,expired,blocked',
            'access_expires_at' => 'nullable|date',
            'limits_json' => 'nullable|array',
            'external_source' => 'nullable|string|max:100',
            'external_request_id' => 'nullable|string|max:191',
        ]);

        if (($validated['access_type'] ?? 'regular') === 'demo' && !isset($validated['limits_json'])) {
            $validated['limits_json'] = $this->tenantAccessService->getDefaultDemoLimits();
        }

        $tenant = Tenant::create($validated);
        $tenant->loadCount('users');

        return response()->json([
            'success' => true,
            'data' => $this->formatTenant($tenant),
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
            'access_type' => 'nullable|string|in:regular,demo',
            'access_status' => 'nullable|string|in:active,expired,blocked',
            'access_expires_at' => 'nullable|date',
            'limits_json' => 'nullable|array',
            'external_source' => 'nullable|string|max:100',
            'external_request_id' => 'nullable|string|max:191',
        ]);

        if (($validated['access_type'] ?? $tenant->access_type ?? 'regular') === 'demo'
            && !array_key_exists('limits_json', $validated)
            && !is_array($tenant->limits_json)) {
            $validated['limits_json'] = $this->tenantAccessService->getDefaultDemoLimits();
        }

        $tenant->update($validated);
        $tenant->loadCount('users');

        return response()->json([
            'success' => true,
            'data' => $this->formatTenant($tenant),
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

    private function formatTenants(Collection $tenants): array
    {
        return $tenants->map(fn (Tenant $tenant) => $this->formatTenant($tenant))->all();
    }

    private function formatTenant(Tenant $tenant): array
    {
        $resolvedAccessStatus = $tenant->isExpired() ? 'expired' : ($tenant->access_status ?: 'active');

        return [
            'id' => $tenant->id,
            'name' => $tenant->name,
            'slug' => $tenant->slug,
            'is_active' => $tenant->is_active,
            'users_count' => $tenant->users_count,
            'access_type' => $tenant->access_type ?: 'regular',
            'access_status' => $resolvedAccessStatus,
            'access_expires_at' => $tenant->access_expires_at?->toISOString(),
            'limits_json' => $tenant->limits_json,
            'external_source' => $tenant->external_source,
            'external_request_id' => $tenant->external_request_id,
            'created_at' => $tenant->created_at?->toISOString(),
            'updated_at' => $tenant->updated_at?->toISOString(),
        ];
    }
}
