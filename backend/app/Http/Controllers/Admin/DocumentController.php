<?php

namespace App\Http\Controllers\Admin;

use App\Enums\DocumentStatus;
use App\Exceptions\DemoAccessException;
use App\Facades\RAG;
use App\Http\Controllers\Controller;
use App\Models\Document;
use App\Models\DocumentUploadBatch;
use App\Models\Role;
use App\Services\TenantAccessService;
use InvalidArgumentException;
use Illuminate\Database\QueryException;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Collection;
use Illuminate\Support\Facades\Log;
use Throwable;

class DocumentController extends Controller
{
    private const DEFAULT_ADMIN_ROLE_NAMES = [
        'админ',
        'admin',
        'администратор',
        'administrator',
    ];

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

        $documents = collect($paginated->items());
        $this->syncProcessingStatuses($documents);

        $documents = $documents->map(function ($doc) {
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

        $tenantId = (int) $validated['tenant_id'];
        $this->assertTenantAccess($request, $tenantId);

        /** @var UploadedFile $file */
        $file = $request->file('file');
        $document = $this->createDocumentForUpload(
            file: $file,
            tenantId: $tenantId,
            roleIds: $validated['roles'] ?? [],
            permissionIds: $validated['permissions'] ?? [],
            customName: $validated['name'] ?? null,
        );

        return response()->json([
            'success' => true,
            'data' => $this->formatDocument($document),
        ], 201);
    }

    /**
     * Массовая загрузка документов одним запросом.
     */
    public function storeBatch(Request $request): JsonResponse
    {
        $validated = $request->validate([
            'files' => 'required|array|min:1|max:50',
            'files.*' => 'file|max:30720',
            'tenant_id' => 'required|exists:tenants,id',
            'roles' => 'nullable|array',
            'roles.*' => 'exists:roles,id',
            'permissions' => 'nullable|array',
            'permissions.*' => 'exists:permissions,id',
        ]);

        $tenantId = (int) $validated['tenant_id'];
        $this->assertTenantAccess($request, $tenantId);

        $files = $request->file('files', []);
        $batch = DocumentUploadBatch::create([
            'tenant_id' => $tenantId,
            'user_id' => $request->user()?->id,
            'status' => 'processing',
            'total_files' => count($files),
        ]);

        $accepted = [];
        $rejected = [];
        $roleIds = $validated['roles'] ?? [];
        $permissionIds = $validated['permissions'] ?? [];

        foreach ($files as $file) {
            try {
                if (!$file instanceof UploadedFile) {
                    throw new \RuntimeException('Некорректный формат файла');
                }

                $document = $this->createDocumentForUpload(
                    file: $file,
                    tenantId: $tenantId,
                    roleIds: $roleIds,
                    permissionIds: $permissionIds,
                    uploadBatchId: $batch->id,
                );

                $accepted[] = $this->formatDocument($document);
            } catch (Throwable $exception) {
                Log::warning('Не удалось загрузить файл в batch', [
                    'batch_id' => $batch->id,
                    'tenant_id' => $tenantId,
                    'file_name' => $file instanceof UploadedFile ? $file->getClientOriginalName() : 'unknown',
                    'error' => $exception->getMessage(),
                ]);

                $rejected[] = [
                    'file_name' => $file instanceof UploadedFile ? $file->getClientOriginalName() : 'unknown',
                    'reason' => $this->mapUploadExceptionToReason($exception),
                ];
            }
        }

        $batchStatus = count($accepted) > 0 ? 'processing' : 'error';
        $batch->update([
            'status' => $batchStatus,
            'accepted_files' => count($accepted),
            'rejected_files' => count($rejected),
        ]);

        return response()->json([
            'success' => true,
            'data' => [
                'batch_id' => $batch->id,
                'status' => $batch->status,
                'summary' => [
                    'total' => $batch->total_files,
                    'accepted' => $batch->accepted_files,
                    'rejected' => $batch->rejected_files,
                ],
                'documents' => $accepted,
                'rejected' => $rejected,
            ],
        ], 202);
    }

    /**
     * Получить текущий статус массовой загрузки.
     */
    public function showBatch(Request $request, int $batchId): JsonResponse
    {
        $batch = DocumentUploadBatch::with([
            'documents.user',
            'documents.roles',
            'documents.permissions',
        ])->findOrFail($batchId);

        $this->assertTenantAccess($request, (int) $batch->tenant_id);

        $documents = $batch->documents;
        $this->syncProcessingStatuses($documents);

        $progress = [
            'total' => $batch->total_files,
            'queued' => 0,
            'processing' => 0,
            'indexed' => 0,
            'error' => 0,
        ];

        foreach ($documents as $document) {
            $statusValue = $document->rag_status?->value ?? (string) $document->rag_status;

            if ($statusValue === DocumentStatus::INDEXED->value) {
                $progress['indexed']++;
                continue;
            }

            if ($statusValue === DocumentStatus::ERROR->value) {
                $progress['error']++;
                continue;
            }

            if ($statusValue === DocumentStatus::QUEUED->value) {
                $progress['queued']++;
                continue;
            }

            $progress['processing']++;
        }

        $batch->update([
            'status' => $this->resolveBatchStatus($batch->total_files, $progress['indexed'], $progress['error']),
            'indexed_files' => $progress['indexed'],
            'error_files' => $progress['error'],
        ]);

        return response()->json([
            'success' => true,
            'data' => [
                'batch_id' => $batch->id,
                'status' => $batch->status,
                'summary' => [
                    'total' => $batch->total_files,
                    'accepted' => $batch->accepted_files,
                    'rejected' => $batch->rejected_files,
                ],
                'progress' => $progress,
                'documents' => $documents->map(fn (Document $doc) => $this->formatDocument($doc))->values(),
            ],
        ]);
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

    private function syncProcessingStatuses(Collection $documents): void
    {
        $processingStatuses = [
            DocumentStatus::QUEUED->value,
            DocumentStatus::CONVERTED->value,
            DocumentStatus::CHUNKED->value,
            DocumentStatus::EMBEDDED->value,
            DocumentStatus::RETRYING->value,
        ];

        $candidates = $documents->filter(function (Document $document) use ($processingStatuses) {
            $currentStatus = $document->rag_status?->value ?? $document->rag_status;

            return !empty($document->rag_job_id)
                && is_string($currentStatus)
                && in_array($currentStatus, $processingStatuses, true);
        });

        if ($candidates->isEmpty()) {
            return;
        }

        $jobStatuses = RAG::getJobsBatchStatus($candidates->pluck('rag_job_id')->all());
        if (empty($jobStatuses)) {
            return;
        }

        foreach ($candidates as $document) {
            $jobId = (string) $document->rag_job_id;
            $payload = $jobStatuses[$jobId] ?? null;
            if (!is_array($payload)) {
                continue;
            }

            $statusRaw = $payload['status'] ?? null;

            try {
                $status = DocumentStatus::fromString(is_string($statusRaw) ? $statusRaw : null);
            } catch (InvalidArgumentException) {
                continue;
            }

            if ($status->isSuccess()) {
                $document->update([
                    'rag_status' => DocumentStatus::INDEXED,
                    'rag_document_id' => $payload['document_id'] ?? $document->rag_document_id ?? $document->id,
                    'rag_indexed_at' => $document->rag_indexed_at ?? now(),
                    'rag_error' => null,
                ]);
                continue;
            }

            if ($status->isError()) {
                $document->update([
                    'rag_status' => DocumentStatus::ERROR,
                    'rag_error' => is_string($payload['detail'] ?? null)
                        ? $payload['detail']
                        : ($document->rag_error ?: 'RAG processing failed'),
                ]);
                continue;
            }

            if ($status->isProcessing() && $document->rag_status !== $status) {
                $document->update(['rag_status' => $status]);
            }
        }
    }

    private function createDocumentForUpload(
        UploadedFile $file,
        int $tenantId,
        array $roleIds = [],
        array $permissionIds = [],
        ?string $customName = null,
        ?int $uploadBatchId = null,
    ): Document {
        $this->tenantAccessService->assertCanUploadDocument(
            tenantId: $tenantId,
            fileSizeBytes: (int) $file->getSize(),
        );

        $name = $customName ?: pathinfo($file->getClientOriginalName(), PATHINFO_FILENAME);
        $document = Document::create([
            'name' => $name,
            'tenant_id' => $tenantId,
            'upload_batch_id' => $uploadBatchId,
            'content_hash' => md5_file($file->getRealPath()),
            'rag_status' => DocumentStatus::QUEUED->value,
        ]);

        $document->addMedia($file)
            ->toMediaCollection('documents', 'documents');

        RAG::publish($document);

        Log::info('Документ отправлен на обработку RAG', [
            'document_id' => $document->id,
            'tenant_id' => $document->tenant_id,
            'upload_batch_id' => $uploadBatchId,
        ]);

        $resolvedRoleIds = $this->resolveRoleIdsForUpload($roleIds, $tenantId);
        $teamKey = config('permission.column_names.team_foreign_key') ?? 'tenant_id';
        if (!empty($resolvedRoleIds)) {
            $document->roles()->syncWithPivotValues($resolvedRoleIds, [$teamKey => $tenantId]);
        } else {
            Log::warning('Документ загружен без ролей: роль администратора не найдена', [
                'document_id' => $document->id,
                'tenant_id' => $tenantId,
            ]);
        }

        if (!empty($permissionIds)) {
            $document->permissions()->syncWithPivotValues($permissionIds, [$teamKey => $tenantId]);
        }

        $document->load(['user', 'roles', 'permissions']);

        return $document;
    }

    private function resolveRoleIdsForUpload(array $roleIds, int $tenantId): array
    {
        $providedRoleIds = array_values(array_unique(array_map(static fn ($id) => (int) $id, $roleIds)));
        if (!empty($providedRoleIds)) {
            return $providedRoleIds;
        }

        $adminRoleId = Role::query()
            ->where('tenant_id', $tenantId)
            ->whereRaw('LOWER(name) IN (?, ?, ?, ?)', self::DEFAULT_ADMIN_ROLE_NAMES)
            ->value('id');

        return $adminRoleId ? [(int) $adminRoleId] : [];
    }

    private function assertTenantAccess(Request $request, int $tenantId): void
    {
        $currentUser = $request->user();
        if (!$currentUser->is_super_admin && (int) $currentUser->tenant_id !== $tenantId) {
            abort(403, 'Нет доступа');
        }
    }

    private function resolveBatchStatus(int $total, int $indexed, int $error): string
    {
        if ($total === 0) {
            return 'error';
        }

        if ($indexed + $error >= $total) {
            return $indexed > 0 ? 'completed' : 'error';
        }

        return 'processing';
    }

    private function mapUploadExceptionToReason(Throwable $exception): string
    {
        if ($exception instanceof DemoAccessException) {
            if ($exception->errorCode === TenantAccessService::CODE_DEMO_EXPIRED) {
                return 'Срок demo-доступа для организации истёк';
            }

            if ($exception->errorCode === TenantAccessService::CODE_TENANT_BLOCKED) {
                return 'Доступ к организации ограничен';
            }

            if ($exception->errorCode === TenantAccessService::CODE_LIMIT_EXCEEDED) {
                $limitKey = (string) ($exception->context['limit_key'] ?? '');
                $limit = (int) ($exception->context['limit'] ?? 0);

                return match ($limitKey) {
                    'max_documents' => $limit > 0
                        ? "Достигнут лимит документов для организации ({$limit})"
                        : 'Достигнут лимит документов для организации',
                    'max_storage_mb' => $limit > 0
                        ? "Превышен лимит хранилища организации ({$limit} МБ)"
                        : 'Превышен лимит хранилища организации',
                    'max_document_size_mb' => $limit > 0
                        ? "Файл превышает лимит размера для организации ({$limit} МБ)"
                        : 'Файл превышает лимит размера для организации',
                    default => 'Превышены ограничения demo-доступа для организации',
                };
            }

            return $exception->getMessage() ?: 'Ограничение доступа организации';
        }

        if ($exception instanceof QueryException) {
            $sqlState = (string) ($exception->errorInfo[0] ?? '');
            $details = mb_strtolower((string) ($exception->errorInfo[2] ?? $exception->getMessage()));

            if ($sqlState === '23505' && str_contains($details, 'documents_tenant_content_hash_unique')) {
                return 'Документ с таким содержимым уже загружен в этой организации';
            }

            if ($sqlState === '23505' && str_contains($details, 'documents_content_hash_unique')) {
                return 'Документ с таким содержимым уже существует';
            }
        }

        $message = mb_strtolower($exception->getMessage());

        if (str_contains($message, 'некорректный формат файла')) {
            return 'Некорректный формат файла';
        }

        if (str_contains($message, 'максимальный размер') || str_contains($message, 'слишком большой')) {
            return 'Файл превышает допустимый размер';
        }

        if (
            preg_match('/[а-яё]/iu', $exception->getMessage())
            && !str_contains($message, 'sqlstate')
            && !str_contains($message, 'duplicate key')
            && !str_contains($message, 'insert into')
        ) {
            return mb_strimwidth($exception->getMessage(), 0, 240, '...');
        }

        return 'Не удалось загрузить файл';
    }
}
