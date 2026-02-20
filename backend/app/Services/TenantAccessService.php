<?php

namespace App\Services;

use App\Exceptions\DemoAccessException;
use App\Models\AiUsageEvent;
use App\Models\Document;
use App\Models\Tenant;
use App\Models\User;
use App\Support\AiUsage;
use Illuminate\Support\Facades\DB;

class TenantAccessService
{
    public const CODE_DEMO_EXPIRED = 'DEMO_EXPIRED';
    public const CODE_LIMIT_EXCEEDED = 'DEMO_LIMIT_EXCEEDED';
    public const CODE_TENANT_BLOCKED = 'TENANT_BLOCKED';

    public function __construct(
        private readonly DemoSettingsService $demoSettingsService,
    ) {}

    public function assertUserCanAuthenticate(User $user): void
    {
        $this->assertTenantAccessForUser($user);
    }

    public function assertTenantAccessForUser(User $user): void
    {
        if ($user->is_super_admin || !$user->tenant_id) {
            return;
        }

        $tenant = $this->getTenantById($user->tenant_id);
        if (!$tenant) {
            return;
        }

        $this->assertTenantAccessible($tenant);
    }

    public function assertCanCreateUser(int $tenantId): void
    {
        $tenant = $this->getTenantOrFail($tenantId);
        $this->assertTenantAccessible($tenant);

        if (!$this->isDemoTenant($tenant)) {
            return;
        }

        $limits = $this->getTenantLimits($tenant);
        $limit = $limits['max_users'] ?? 0;
        if ($limit <= 0) {
            return;
        }

        $used = User::query()
            ->withoutGlobalScopes()
            ->where('tenant_id', $tenant->id)
            ->count();

        if ($used >= $limit) {
            $this->throwLimitExceeded('max_users', $used, $limit);
        }
    }

    public function assertCanUploadDocument(int $tenantId, int $fileSizeBytes): void
    {
        $tenant = $this->getTenantOrFail($tenantId);
        $this->assertTenantAccessible($tenant);

        if (!$this->isDemoTenant($tenant)) {
            return;
        }

        $limits = $this->getTenantLimits($tenant);

        $maxDocumentSizeMb = $limits['max_document_size_mb'] ?? 0;
        if ($maxDocumentSizeMb > 0) {
            $maxBytes = $maxDocumentSizeMb * 1024 * 1024;
            if ($fileSizeBytes > $maxBytes) {
                $this->throwLimitExceeded(
                    limitKey: 'max_document_size_mb',
                    used: (int) ceil($fileSizeBytes / (1024 * 1024)),
                    limit: $maxDocumentSizeMb,
                );
            }
        }

        $documentsCount = Document::query()
            ->withoutGlobalScopes()
            ->where('tenant_id', $tenant->id)
            ->count();

        $maxDocuments = $limits['max_documents'] ?? 0;
        if ($maxDocuments > 0 && $documentsCount >= $maxDocuments) {
            $this->throwLimitExceeded('max_documents', $documentsCount, $maxDocuments);
        }

        $storageBytes = $this->getTenantStorageBytes($tenant->id);
        $maxStorageMb = $limits['max_storage_mb'] ?? 0;
        if ($maxStorageMb > 0) {
            $maxStorageBytes = $maxStorageMb * 1024 * 1024;
            if (($storageBytes + $fileSizeBytes) > $maxStorageBytes) {
                $this->throwLimitExceeded(
                    limitKey: 'max_storage_mb',
                    used: (int) ceil($storageBytes / (1024 * 1024)),
                    limit: $maxStorageMb,
                );
            }
        }
    }

    public function assertCanUseChat(User $user): void
    {
        $tenant = $this->resolveAndAssertTenant($user);
        if (!$tenant || !$this->isDemoTenant($tenant)) {
            return;
        }

        $limits = $this->getTenantLimits($tenant);
        $usage = $this->getUsageMetrics($tenant->id);

        $maxRequests = $limits['max_requests_per_day'] ?? 0;
        if ($maxRequests > 0 && $usage['max_requests_per_day'] >= $maxRequests) {
            $this->throwLimitExceeded('max_requests_per_day', $usage['max_requests_per_day'], $maxRequests);
        }

        $maxTokens = $limits['max_tokens_per_day'] ?? 0;
        if ($maxTokens > 0 && $usage['max_tokens_per_day'] >= $maxTokens) {
            $this->throwLimitExceeded('max_tokens_per_day', $usage['max_tokens_per_day'], $maxTokens);
        }
    }

    public function assertCanTranscribe(User $user, ?int $durationSeconds = null): void
    {
        $tenant = $this->resolveAndAssertTenant($user);
        if (!$tenant || !$this->isDemoTenant($tenant)) {
            return;
        }

        $limits = $this->getTenantLimits($tenant);
        $maxSeconds = $limits['max_stt_seconds_per_day'] ?? 0;
        if ($maxSeconds <= 0) {
            return;
        }

        $usage = $this->getUsageMetrics($tenant->id);
        $expectedTotal = $usage['max_stt_seconds_per_day'] + max(0, (int) ($durationSeconds ?? 0));
        if ($expectedTotal > $maxSeconds) {
            $this->throwLimitExceeded('max_stt_seconds_per_day', $usage['max_stt_seconds_per_day'], $maxSeconds);
        }
    }

    public function getAccessStateForUser(?User $user): array
    {
        if (!$user || $user->is_super_admin || !$user->tenant_id) {
            return [
                'access_type' => 'regular',
                'access_status' => 'active',
                'is_demo' => false,
                'is_expired' => false,
                'expires_at' => null,
                'remaining_seconds' => null,
                'limits' => [],
                'usage' => [],
                'remaining' => [],
                'low_limits' => [],
            ];
        }

        $tenant = $this->getTenantById($user->tenant_id);
        if (!$tenant) {
            return [
                'access_type' => 'regular',
                'access_status' => 'active',
                'is_demo' => false,
                'is_expired' => false,
                'expires_at' => null,
                'remaining_seconds' => null,
                'limits' => [],
                'usage' => [],
                'remaining' => [],
                'low_limits' => [],
            ];
        }

        $status = $this->resolveAccessStatus($tenant);
        $isDemo = $this->isDemoTenant($tenant);
        $expiresAt = $tenant->access_expires_at?->toISOString();
        $remainingSeconds = $tenant->access_expires_at
            ? max(0, now()->diffInSeconds($tenant->access_expires_at, false))
            : null;

        if (!$isDemo) {
            return [
                'access_type' => 'regular',
                'access_status' => $status,
                'is_demo' => false,
                'is_expired' => false,
                'expires_at' => $expiresAt,
                'remaining_seconds' => $remainingSeconds,
                'limits' => [],
                'usage' => [],
                'remaining' => [],
                'low_limits' => [],
            ];
        }

        $limits = $this->getTenantLimits($tenant);
        $usage = [
            'max_users' => User::query()->withoutGlobalScopes()->where('tenant_id', $tenant->id)->count(),
            'max_documents' => Document::query()->withoutGlobalScopes()->where('tenant_id', $tenant->id)->count(),
            'max_storage_mb' => (int) ceil($this->getTenantStorageBytes($tenant->id) / (1024 * 1024)),
            ...$this->getUsageMetrics($tenant->id),
        ];

        $remaining = [];
        $lowLimits = [];
        foreach ($limits as $key => $limit) {
            $used = (int) ($usage[$key] ?? 0);
            $remaining[$key] = max(0, $limit - $used);

            if ($limit > 0 && $remaining[$key] <= (int) floor($limit * 0.2)) {
                $lowLimits[] = $key;
            }
        }

        return [
            'access_type' => 'demo',
            'access_status' => $status,
            'is_demo' => true,
            'is_expired' => $status === 'expired',
            'expires_at' => $expiresAt,
            'remaining_seconds' => $remainingSeconds,
            'limits' => $limits,
            'usage' => $usage,
            'remaining' => $remaining,
            'low_limits' => $lowLimits,
        ];
    }

    public function getDefaultDemoLimits(): array
    {
        return $this->demoSettingsService->getDefaultDemoLimits();
    }

    private function getTenantLimits(Tenant $tenant): array
    {
        $defaultLimits = $this->getDefaultDemoLimits();

        if (!is_array($tenant->limits_json)) {
            return $defaultLimits;
        }

        $merged = array_merge($defaultLimits, $tenant->limits_json);

        foreach ($defaultLimits as $key => $value) {
            $merged[$key] = max(0, (int) ($merged[$key] ?? $value));
        }

        return $merged;
    }

    private function getTenantStorageBytes(int $tenantId): int
    {
        return (int) DB::table('media')
            ->join('documents', function ($join) {
                $join
                    ->on('media.model_id', '=', 'documents.id')
                    ->where('media.model_type', '=', Document::class);
            })
            ->where('documents.tenant_id', $tenantId)
            ->sum('media.size');
    }

    private function getUsageMetrics(int $tenantId): array
    {
        $startOfDay = now()->startOfDay();

        $ragUsageQuery = AiUsageEvent::query()
            ->withoutGlobalScopes()
            ->where('tenant_id', $tenantId)
            ->where('service', AiUsage::SERVICE_RAG_LLM)
            ->where('operation', AiUsage::OPERATION_ANSWER)
            ->where('occurred_at', '>=', $startOfDay);

        $ragRequestsPerDay = (int) (clone $ragUsageQuery)->sum('requests_count');
        $ragTokensPerDay = (int) (clone $ragUsageQuery)->sum('total_tokens');

        $sttSecondsPerDay = (int) AiUsageEvent::query()
            ->withoutGlobalScopes()
            ->where('tenant_id', $tenantId)
            ->where('service', AiUsage::SERVICE_YANDEX_STT)
            ->where('operation', AiUsage::OPERATION_TRANSCRIBE)
            ->where('occurred_at', '>=', $startOfDay)
            ->sum('audio_seconds');

        return [
            'max_requests_per_day' => $ragRequestsPerDay,
            'max_tokens_per_day' => $ragTokensPerDay,
            'max_stt_seconds_per_day' => $sttSecondsPerDay,
        ];
    }

    /**
     * Загружает tenant и проверяет доступность за один запрос к БД.
     * Возвращает null для super_admin или пользователей без tenant_id.
     */
    private function resolveAndAssertTenant(User $user): ?Tenant
    {
        if ($user->is_super_admin || !$user->tenant_id) {
            return null;
        }

        $tenant = $this->getTenantById($user->tenant_id);
        if (!$tenant) {
            return null;
        }

        $this->assertTenantAccessible($tenant);

        return $tenant;
    }

    private function getTenantOrFail(int $tenantId): Tenant
    {
        $tenant = $this->getTenantById($tenantId);

        if (!$tenant) {
            throw new DemoAccessException(
                errorCode: self::CODE_TENANT_BLOCKED,
                message: 'Организация не найдена.',
                status: 404,
            );
        }

        return $tenant;
    }

    private function getTenantById(int $tenantId): ?Tenant
    {
        return Tenant::query()->withoutGlobalScopes()->find($tenantId);
    }

    private function assertTenantAccessible(Tenant $tenant): void
    {
        if (!$tenant->is_active) {
            throw new DemoAccessException(
                errorCode: self::CODE_TENANT_BLOCKED,
                message: 'Организация деактивирована.',
                status: 403,
            );
        }

        $status = $this->resolveAccessStatus($tenant);

        if ($status === 'expired') {
            throw new DemoAccessException(
                errorCode: self::CODE_DEMO_EXPIRED,
                message: 'Срок demo-доступа истёк.',
                status: 403,
                context: [
                    'expires_at' => $tenant->access_expires_at?->toISOString(),
                ],
            );
        }

        if ($status === 'blocked') {
            throw new DemoAccessException(
                errorCode: self::CODE_TENANT_BLOCKED,
                message: 'Доступ к организации заблокирован.',
                status: 403,
            );
        }
    }

    private function isDemoTenant(Tenant $tenant): bool
    {
        return $tenant->access_type === 'demo';
    }

    private function resolveAccessStatus(Tenant $tenant): string
    {
        if ($this->isDemoTenant($tenant) && $tenant->access_expires_at && $tenant->access_expires_at->isPast()) {
            return 'expired';
        }

        $status = $tenant->access_status ?: 'active';

        return in_array($status, ['active', 'expired', 'blocked'], true)
            ? $status
            : 'active';
    }

    private function throwLimitExceeded(string $limitKey, int $used, int $limit): void
    {
        throw new DemoAccessException(
            errorCode: self::CODE_LIMIT_EXCEEDED,
            message: 'Превышен лимит demo-доступа.',
            status: 429,
            context: [
                'limit_key' => $limitKey,
                'used' => $used,
                'limit' => $limit,
                'resets_at' => now()->endOfDay()->toISOString(),
            ],
        );
    }
}
