<?php

namespace App\Services;

use App\Exceptions\DemoAccessException;
use App\Jobs\SendDemoAccessEmailJob;
use App\Mail\DemoManagerNotificationMail;
use Illuminate\Support\Facades\Mail;
use App\Models\DemoRequest;
use App\Models\Permission;
use App\Models\Role;
use App\Models\Tenant;
use App\Models\User;
use Illuminate\Support\Facades\Crypt;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Str;
use Spatie\Permission\PermissionRegistrar;
use Throwable;

class DemoProvisioningService
{
    public function __construct(
        private readonly TenantAccessService $tenantAccessService,
        private readonly DemoSettingsService $demoSettingsService,
    ) {}

    public function assertApiKey(?string $providedApiKey, array $payload, ?string $ipAddress, ?string $userAgent): void
    {
        $configuredApiKey = (string) ($this->demoSettingsService->getApiKey() ?? '');

        if ($configuredApiKey === '') {
            $this->registerRejectedRequest(
                requestData: $this->buildRequestData($payload, $ipAddress, $userAgent),
                reason: 'missing_api_key_config',
            );

            throw new DemoAccessException(
                errorCode: 'DEMO_INTEGRATION_NOT_CONFIGURED',
                message: 'Интеграция demo-формы не настроена.',
                status: 503,
            );
        }

        if (!$providedApiKey || !hash_equals($configuredApiKey, $providedApiKey)) {
            $this->registerRejectedRequest(
                requestData: $this->buildRequestData($payload, $ipAddress, $userAgent),
                reason: 'invalid_api_key',
            );

            throw new DemoAccessException(
                errorCode: 'DEMO_UNAUTHORIZED',
                message: 'Некорректный API-ключ внешней формы.',
                status: 401,
            );
        }
    }

    public function createDemoAccessManual(array $payload, ?array $customLimits = null): array
    {
        $payload['source'] = $payload['source'] ?? 'admin_manual';

        $requestData = $this->buildRequestData($payload, null, null);

        $existingUser = User::query()
            ->withoutGlobalScopes()
            ->with('tenant')
            ->where('email', $requestData['email_normalized'])
            ->first();

        if ($existingUser && (!$existingUser->tenant || $existingUser->tenant->access_type !== 'demo')) {
            throw new DemoAccessException(
                errorCode: 'DEMO_EMAIL_ALREADY_USED',
                message: 'Email уже используется в основной системе.',
                status: 409,
            );
        }

        $demoRequest = DemoRequest::create(array_merge($requestData, [
            'status' => DemoRequest::STATUS_PENDING,
        ]));

        return $this->provision($demoRequest, $requestData, $existingUser, $customLimits);
    }

    public function createDemoAccess(array $payload, ?string $ipAddress, ?string $userAgent): array
    {
        if (!$this->demoSettingsService->isEnabled()) {
            throw new DemoAccessException(
                errorCode: 'DEMO_DISABLED',
                message: 'Создание demo-доступов временно отключено.',
                status: 503,
            );
        }

        $requestData = $this->buildRequestData($payload, $ipAddress, $userAgent);

        $this->assertFingerprintThrottle($requestData);
        $this->assertCooldownByEmail($requestData);

        $existingUser = User::query()
            ->withoutGlobalScopes()
            ->with('tenant')
            ->where('email', $requestData['email_normalized'])
            ->first();

        if ($existingUser && (!$existingUser->tenant || $existingUser->tenant->access_type !== 'demo')) {
            $this->registerRejectedRequest($requestData, 'email_already_used');

            throw new DemoAccessException(
                errorCode: 'DEMO_EMAIL_ALREADY_USED',
                message: 'Email уже используется в основной системе.',
                status: 409,
            );
        }

        $demoRequest = DemoRequest::create(array_merge($requestData, [
            'status' => DemoRequest::STATUS_PENDING,
        ]));

        return $this->provision($demoRequest, $requestData, $existingUser);
    }

    private function provision(DemoRequest $demoRequest, array $requestData, ?User $existingUser, ?array $customLimits = null): array
    {
        try {
            $result = DB::transaction(function () use ($demoRequest, $requestData, $existingUser, $customLimits) {
                $expiresAt = now()->addDays($this->demoSettingsService->getDays());
                $defaults = $this->demoSettingsService->getDefaultDemoLimits();
                $limits = $customLimits ? array_merge($defaults, $customLimits) : $defaults;

                $temporaryPassword = Str::password(14, true, true, false, false);

                if ($existingUser && $existingUser->tenant) {
                    $tenant = Tenant::query()
                        ->withoutGlobalScopes()
                        ->findOrFail($existingUser->tenant->id);

                    $tenant->update([
                        'name' => $requestData['company'] ?: $tenant->name,
                        'is_active' => true,
                        'access_type' => 'demo',
                        'access_status' => 'active',
                        'access_expires_at' => $expiresAt,
                        'limits_json' => $limits,
                        'external_source' => $requestData['source'],
                        'external_request_id' => (string) $demoRequest->id,
                    ]);

                    $existingUser->update([
                        'name' => $requestData['name'],
                        'password' => Hash::make($temporaryPassword),
                        'is_approved' => true,
                    ]);

                    $existingUser->tokens()->delete();

                    $roleAdmin = $this->ensureTenantRoles($tenant);
                    $user = $existingUser;
                    $this->assignRoleForTenant($user, $roleAdmin, $tenant->id);
                } else {
                    $tenant = Tenant::create([
                        'name' => $requestData['company'] ?: ('Demo ' . $requestData['name']),
                        'slug' => $this->generateUniqueTenantSlug($requestData['company'] ?: $requestData['name']),
                        'is_active' => true,
                        'access_type' => 'demo',
                        'access_status' => 'active',
                        'access_expires_at' => $expiresAt,
                        'limits_json' => $limits,
                        'external_source' => $requestData['source'],
                        'external_request_id' => (string) $demoRequest->id,
                    ]);

                    $roleAdmin = $this->ensureTenantRoles($tenant);

                    $user = User::create([
                        'name' => $requestData['name'],
                        'email' => $requestData['email_normalized'],
                        'password' => Hash::make($temporaryPassword),
                        'tenant_id' => $tenant->id,
                        'is_super_admin' => false,
                        'is_approved' => true,
                    ]);

                    $this->assignRoleForTenant($user, $roleAdmin, $tenant->id);
                }

                $cooldownUntil = now()->addHours($this->demoSettingsService->getCooldownHours());

                $demoRequest->update([
                    'status' => DemoRequest::STATUS_SENT,
                    'reason' => null,
                    'processed_at' => now(),
                    'cooldown_until' => $cooldownUntil,
                    'tenant_id' => $tenant->id,
                    'user_id' => $user->id,
                    'temp_password' => $temporaryPassword,
                ]);

                SendDemoAccessEmailJob::dispatch(
                    $user->email,
                    $user->name,
                    $tenant->name,
                    $temporaryPassword,
                    $expiresAt->toISOString(),
                    (string) config('demo.frontend_url', config('app.url') . '/chat'),
                    (string) config('demo.admin_url', config('app.url') . '/dashboard/auth'),
                );

                $this->notifyManagers($demoRequest, $requestData, $expiresAt->toISOString());

                return [
                    'request_id' => $demoRequest->id,
                    'tenant_id' => $tenant->id,
                    'user_id' => $user->id,
                    'demo_expires_at' => $expiresAt->toISOString(),
                ];
            });

            return $result;
        } catch (Throwable $exception) {
            Log::error('Demo provisioning failed', [
                'request_id' => $demoRequest->id,
                'email' => $requestData['email_normalized'],
                'error' => $exception->getMessage(),
            ]);

            $demoRequest->update([
                'status' => DemoRequest::STATUS_FAILED,
                'reason' => 'provision_failed',
                'processed_at' => now(),
            ]);

            throw new DemoAccessException(
                errorCode: 'DEMO_PROVISION_FAILED',
                message: 'Не удалось создать demo-доступ. Попробуйте позже.',
                status: 500,
            );
        }
    }

    private function assertFingerprintThrottle(array $requestData): void
    {
        $hourLimit = $this->demoSettingsService->getThrottlePerHour();
        $dayLimit = $this->demoSettingsService->getThrottlePerDay();

        $fingerprintHash = $requestData['fingerprint_hash'];

        if ($fingerprintHash && $hourLimit > 0) {
            $hourRequests = DemoRequest::query()
                ->where('fingerprint_hash', $fingerprintHash)
                ->where('created_at', '>=', now()->subHour())
                ->count();

            if ($hourRequests >= $hourLimit) {
                $this->registerRejectedRequest($requestData, 'fingerprint_throttle_hour');

                throw new DemoAccessException(
                    errorCode: 'DEMO_THROTTLED',
                    message: 'Превышен лимит заявок. Попробуйте позже.',
                    status: 429,
                );
            }
        }

        if ($fingerprintHash && $dayLimit > 0) {
            $dayRequests = DemoRequest::query()
                ->where('fingerprint_hash', $fingerprintHash)
                ->where('created_at', '>=', now()->subDay())
                ->count();

            if ($dayRequests >= $dayLimit) {
                $this->registerRejectedRequest($requestData, 'fingerprint_throttle_day');

                throw new DemoAccessException(
                    errorCode: 'DEMO_THROTTLED',
                    message: 'Суточный лимит заявок исчерпан. Попробуйте завтра.',
                    status: 429,
                );
            }
        }
    }

    private function assertCooldownByEmail(array $requestData): void
    {
        $cooldownHours = $this->demoSettingsService->getCooldownHours();

        $latestSuccess = DemoRequest::query()
            ->where('email_normalized', $requestData['email_normalized'])
            ->where('status', DemoRequest::STATUS_SENT)
            ->latest('created_at')
            ->first();

        if (!$latestSuccess) {
            return;
        }

        $cooldownStart = now()->subHours($cooldownHours);
        if ($latestSuccess->created_at->lte($cooldownStart)) {
            return;
        }

        $nextAvailableAt = $latestSuccess->created_at->copy()->addHours($cooldownHours);
        $requestData['cooldown_until'] = $nextAvailableAt;
        $this->registerRejectedRequest($requestData, 'cooldown_active');

        throw new DemoAccessException(
            errorCode: 'DEMO_COOLDOWN_ACTIVE',
            message: "Повторная заявка доступна после завершения {$cooldownHours}-часового окна.",
            status: 429,
            context: [
                'next_available_at' => $nextAvailableAt->toISOString(),
            ],
        );
    }

    private function buildRequestData(array $payload, ?string $ipAddress, ?string $userAgent): array
    {
        $email = mb_strtolower(trim((string) ($payload['email'] ?? '')));
        $phone = preg_replace('/\D+/', '', (string) ($payload['phone'] ?? ''));

        $normalizedPhone = null;
        if ($phone !== '') {
            $normalizedPhone = '+' . ltrim($phone, '+');
        }

        $company = trim((string) ($payload['company'] ?? ''));
        if ($company === '') {
            $company = null;
        }

        $source = trim((string) ($payload['source'] ?? 'external_form'));

        $fingerprintHash = hash('sha256', implode('|', [
            $email,
            $ipAddress ?? 'unknown',
            mb_substr((string) ($userAgent ?? 'unknown'), 0, 255),
        ]));

        return [
            'company' => $company,
            'name' => trim((string) ($payload['name'] ?? '')),
            'email_normalized' => $email,
            'phone_normalized' => $normalizedPhone,
            'source' => $source,
            'utm' => is_array($payload['utm'] ?? null) ? $payload['utm'] : null,
            'payload' => $payload,
            'ip_address' => $ipAddress,
            'user_agent' => $userAgent,
            'fingerprint_hash' => $fingerprintHash,
        ];
    }

    private function registerRejectedRequest(array $requestData, string $reason): void
    {
        DemoRequest::create(array_merge($requestData, [
            'status' => DemoRequest::STATUS_REJECTED,
            'reason' => $reason,
            'processed_at' => now(),
        ]));
    }

    private function generateUniqueTenantSlug(string $seed): string
    {
        $baseSlug = Str::slug($seed);
        if ($baseSlug === '') {
            $baseSlug = 'demo-access';
        }

        $baseSlug = Str::substr($baseSlug, 0, 40);
        $slug = $baseSlug;

        for ($i = 0; $i < 10; $i++) {
            $exists = Tenant::query()
                ->withoutGlobalScopes()
                ->where('slug', $slug)
                ->exists();

            if (!$exists) {
                return $slug;
            }

            $slug = $baseSlug . '-' . Str::lower(Str::random(5));
        }

        return $baseSlug . '-' . now()->format('YmdHis');
    }

    private function ensureTenantRoles(Tenant $tenant): Role
    {
        $permissionRegistrar = app(PermissionRegistrar::class);
        $previousTeamId = $permissionRegistrar->getPermissionsTeamId();

        try {
            $permissionRegistrar->setPermissionsTeamId($tenant->id);

            $permission = Permission::firstOrCreate([
                'name' => 'чтение',
                'guard_name' => 'web',
                'tenant_id' => $tenant->id,
            ]);

            $roleUser = Role::firstOrCreate([
                'name' => 'пользователь',
                'guard_name' => 'web',
                'tenant_id' => $tenant->id,
            ]);
            $roleUser->syncPermissions([$permission]);

            $roleAdmin = Role::firstOrCreate([
                'name' => 'админ',
                'guard_name' => 'web',
                'tenant_id' => $tenant->id,
            ]);
            $roleAdmin->syncPermissions([$permission]);

            return $roleAdmin;
        } finally {
            $permissionRegistrar->setPermissionsTeamId($previousTeamId);
        }
    }

    private function notifyManagers(DemoRequest $demoRequest, array $requestData, string $expiresAt): void
    {
        $emails = $this->demoSettingsService->getManagerEmails();

        if (empty($emails)) {
            return;
        }

        $mail = new DemoManagerNotificationMail(
            clientName: $requestData['name'],
            clientEmail: $requestData['email_normalized'],
            clientPhone: $requestData['phone_normalized'] ?? '',
            companyName: $requestData['company'] ?? '',
            source: $requestData['source'] ?? 'unknown',
            expiresAt: $expiresAt,
            requestId: $demoRequest->id,
        );

        foreach ($emails as $email) {
            try {
                Mail::to($email)->send($mail);
            } catch (Throwable $e) {
                Log::warning('Не удалось отправить уведомление менеджеру', [
                    'email' => $email,
                    'error' => $e->getMessage(),
                ]);
            }
        }
    }

    private function assignRoleForTenant(User $user, Role $role, int $tenantId): void
    {
        $permissionRegistrar = app(PermissionRegistrar::class);
        $previousTeamId = $permissionRegistrar->getPermissionsTeamId();

        try {
            $permissionRegistrar->setPermissionsTeamId($tenantId);
            $user->syncRoles([$role]);
        } finally {
            $permissionRegistrar->setPermissionsTeamId($previousTeamId);
        }
    }
}
