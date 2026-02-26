<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Models\Document;
use App\Services\TenantAccessService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class DocumentController extends Controller
{
    public function __construct(
        private readonly TenantAccessService $tenantAccessService,
    ) {}

    /**
     * Получить список документов с пагинацией
     */
    public function index(Request $request): JsonResponse
    {
        $query = Document::query()->with(['user', 'roles', 'permissions']);

        // Изоляция данных по организации
        $currentUser = $request->user();
        if (!$currentUser->is_super_admin) {
            $query->where('tenant_id', $currentUser->tenant_id);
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

        $allowedSorts = ['name', 'rag_status', 'created_at'];
        if (in_array($column, $allowedSorts)) {
            $query->orderBy($column, $direction);
        }

        $perPage = min((int) $request->query('per_page', 15), 100);
        $paginated = $query->paginate($perPage);

        $documents = collect($paginated->items())->map(function ($doc) {
            return $this->formatDocument($doc);
        });

        return response()->json([
            'success' => true,
            'data' => $documents,
            'meta' => [
                'current_page' => $paginated->currentPage(),
                'last_page' => $paginated->lastPage(),
                'per_page' => $paginated->perPage(),
                'total' => $paginated->total(),
            ],
        ]);
    }

    /**
     * Загрузить новый документ
     */
    public function store(Request $request): JsonResponse
    {
        $validated = $request->validate([
            'file' => 'required|file|max:30720', // 30 MB
            'name' => 'nullable|string|max:255',
            'tenant_id' => 'required|exists:tenants,id',
            'roles' => 'nullable|array',
            'roles.*' => 'exists:roles,id',
            'permissions' => 'nullable|array',
            'permissions.*' => 'exists:permissions,id',
        ]);

        $file = $request->file('file');
        $name = $validated['name'] ?? pathinfo($file->getClientOriginalName(), PATHINFO_FILENAME);

        $this->tenantAccessService->assertCanUploadDocument(
            tenantId: (int) $validated['tenant_id'],
            fileSizeBytes: (int) $file->getSize(),
        );

        $document = Document::create([
            'name' => $name,
            'tenant_id' => $validated['tenant_id'],
            'content_hash' => md5_file($file->getRealPath()),
            'rag_status' => 'queued',
        ]);

        // Загрузка файла через Spatie MediaLibrary
        $document->addMedia($file)
            ->toMediaCollection('documents', 'documents');

        // Привязка ролей и разрешений с tenant_id в pivot таблице
        $tenantId = $document->tenant_id;
        $teamKey = config('permission.column_names.team_foreign_key') ?? 'tenant_id';

        if (!empty($validated['roles'])) {
            $document->roles()->syncWithPivotValues($validated['roles'], [$teamKey => $tenantId]);
        }

        if (!empty($validated['permissions'])) {
            $document->permissions()->syncWithPivotValues($validated['permissions'], [$teamKey => $tenantId]);
        }

        $document->load(['user', 'roles', 'permissions']);

        return response()->json([
            'success' => true,
            'data' => $this->formatDocument($document),
        ], 201);
    }

    /**
     * Получить документ по ID
     */
    public function show(Request $request, int $id): JsonResponse
    {
        $document = Document::with(['user', 'roles', 'permissions'])->findOrFail($id);

        // Изоляция данных по организации
        $currentUser = $request->user();
        if (!$currentUser->is_super_admin && $document->tenant_id !== $currentUser->tenant_id) {
            abort(403, 'Нет доступа');
        }

        return response()->json([
            'success' => true,
            'data' => $this->formatDocument($document),
        ]);
    }

    /**
     * Обновить документ
     */
    public function update(Request $request, int $id): JsonResponse
    {
        $document = Document::findOrFail($id);

        // Изоляция данных по организации
        $currentUser = $request->user();
        if (!$currentUser->is_super_admin && $document->tenant_id !== $currentUser->tenant_id) {
            abort(403, 'Нет доступа');
        }

        $validated = $request->validate([
            'name' => 'sometimes|required|string|max:255',
            'roles' => 'nullable|array',
            'roles.*' => 'exists:roles,id',
            'permissions' => 'nullable|array',
            'permissions.*' => 'exists:permissions,id',
        ]);

        if (isset($validated['name'])) {
            $document->update(['name' => $validated['name']]);
        }

        // Синхронизация ролей с tenant_id в pivot таблице
        if (isset($validated['roles'])) {
            $tenantId = $document->tenant_id;
            $teamKey = config('permission.column_names.team_foreign_key') ?? 'tenant_id';
            $document->roles()->syncWithPivotValues($validated['roles'], [$teamKey => $tenantId]);
        }

        // Синхронизация разрешений с tenant_id в pivot таблице
        if (isset($validated['permissions'])) {
            $tenantId = $document->tenant_id;
            $teamKey = config('permission.column_names.team_foreign_key') ?? 'tenant_id';
            $document->permissions()->syncWithPivotValues($validated['permissions'], [$teamKey => $tenantId]);
        }

        $document->load(['user', 'roles', 'permissions']);

        return response()->json([
            'success' => true,
            'data' => $this->formatDocument($document),
        ]);
    }

    /**
     * Удалить документ
     */
    public function destroy(Request $request, int $id): JsonResponse
    {
        $document = Document::findOrFail($id);

        // Изоляция данных по организации
        $currentUser = $request->user();
        if (!$currentUser->is_super_admin && $document->tenant_id !== $currentUser->tenant_id) {
            abort(403, 'Нет доступа');
        }

        $document->delete();

        return response()->json([
            'success' => true,
            'message' => 'Документ удалён',
        ]);
    }

    /**
     * Скачать файл документа
     */
    public function download(Request $request, int $id)
    {
        $document = Document::findOrFail($id);

        $currentUser = $request->user();
        if (!$currentUser->is_super_admin && $document->tenant_id !== $currentUser->tenant_id) {
            abort(403, 'Нет доступа');
        }

        $media = $document->getFirstMedia('documents');
        if (!$media) {
            abort(404, 'Файл не найден');
        }

        return $media->toResponse($request);
    }

    /**
     * Форматировать документ для ответа
     */
    private function formatDocument(Document $document): array
    {
        $media = $document->getFirstMedia('documents');
        
        return [
            'id' => $document->id,
            'name' => $document->name,
            'user_id' => $document->user_id,
            'user' => $document->user ? [
                'id' => $document->user->id,
                'name' => $document->user->name,
            ] : null,
            'tenant_id' => $document->tenant_id,
            'content_hash' => $document->content_hash,
            'rag_document_id' => $document->rag_document_id,
            'rag_job_id' => $document->rag_job_id,
            'rag_status' => $document->rag_status?->value ?? $document->rag_status,
            'rag_error' => $document->rag_error,
            'rag_indexed_at' => $document->rag_indexed_at?->toISOString(),
            'roles' => $document->roles->map(fn($r) => ['id' => $r->id, 'name' => $r->name]),
            'permissions' => $document->permissions->map(fn($p) => ['id' => $p->id, 'name' => $p->name]),
            'file_name' => $media?->file_name ?? null,
            'file_url' => $media?->getUrl() ?? null,
            'created_at' => $document->created_at?->toISOString(),
        ];
    }
}
