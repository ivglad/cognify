<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Exceptions\DemoAccessException;
use App\Mail\DemoAccessCredentialsMail;
use App\Mail\DemoManagerNotificationMail;
use App\Models\DemoRequest;
use App\Services\DemoProvisioningService;
use App\Services\DemoSettingsService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Crypt;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Facades\Mail;
use Illuminate\Support\Str;
use Throwable;

class DemoSettingsController extends Controller
{
    public function __construct(
        private readonly DemoSettingsService $demoSettingsService,
        private readonly DemoProvisioningService $demoProvisioningService,
    ) {}

    public function show(): JsonResponse
    {
        return response()->json([
            'success' => true,
            'data' => $this->demoSettingsService->toApiArray(),
        ]);
    }

    public function update(Request $request): JsonResponse
    {
        $validated = $request->validate([
            'is_enabled' => 'sometimes|boolean',
            'api_key' => 'sometimes|nullable|string|max:191',
            'days' => 'sometimes|integer|min:1|max:365',
            'cooldown_hours' => 'sometimes|integer|min:0|max:8760',
            'throttle_per_hour' => 'sometimes|integer|min:0|max:1000',
            'throttle_per_day' => 'sometimes|integer|min:0|max:10000',
            'limits' => 'sometimes|array',
            'limits.max_users' => 'sometimes|integer|min:0',
            'limits.max_documents' => 'sometimes|integer|min:0',
            'limits.max_storage_mb' => 'sometimes|integer|min:0',
            'limits.max_document_size_mb' => 'sometimes|integer|min:0',
            'limits.max_requests_per_day' => 'sometimes|integer|min:0',
            'limits.max_tokens_per_day' => 'sometimes|integer|min:0',
            'limits.max_stt_seconds_per_day' => 'sometimes|integer|min:0',
            'manager_emails' => 'sometimes|array',
            'manager_emails.*' => 'email|max:255',
        ]);

        // Пустая строка api_key означает очистку ключа
        if (array_key_exists('api_key', $validated) && $validated['api_key'] === '') {
            $validated['api_key'] = null;
        }

        $this->demoSettingsService->update($validated);

        return response()->json([
            'success' => true,
            'data' => $this->demoSettingsService->toApiArray(),
        ]);
    }

    public function createManual(Request $request): JsonResponse
    {
        $validated = $request->validate([
            'name' => 'required|string|max:255',
            'email' => 'required|email|max:255',
            'phone' => 'nullable|string|max:32',
            'company' => 'nullable|string|max:255',
            'source' => 'nullable|string|max:100',
            'limits' => 'nullable|array',
            'limits.max_users' => 'sometimes|integer|min:0',
            'limits.max_documents' => 'sometimes|integer|min:0',
            'limits.max_storage_mb' => 'sometimes|integer|min:0',
            'limits.max_document_size_mb' => 'sometimes|integer|min:0',
            'limits.max_requests_per_day' => 'sometimes|integer|min:0',
            'limits.max_tokens_per_day' => 'sometimes|integer|min:0',
            'limits.max_stt_seconds_per_day' => 'sometimes|integer|min:0',
        ]);

        $customLimits = $validated['limits'] ?? null;
        unset($validated['limits']);

        try {
            $result = $this->demoProvisioningService->createDemoAccessManual($validated, $customLimits);
        } catch (DemoAccessException $e) {
            return response()->json([
                'success' => false,
                'error' => $e->errorCode,
                'message' => $e->getMessage(),
            ], $e->status);
        }

        return response()->json([
            'success' => true,
            'data' => $result,
        ], 201);
    }

    public function updateLimits(Request $request, int $id): JsonResponse
    {
        $validated = $request->validate([
            'limits' => 'required|array',
            'limits.max_users' => 'sometimes|integer|min:0',
            'limits.max_documents' => 'sometimes|integer|min:0',
            'limits.max_storage_mb' => 'sometimes|integer|min:0',
            'limits.max_document_size_mb' => 'sometimes|integer|min:0',
            'limits.max_requests_per_day' => 'sometimes|integer|min:0',
            'limits.max_tokens_per_day' => 'sometimes|integer|min:0',
            'limits.max_stt_seconds_per_day' => 'sometimes|integer|min:0',
        ]);

        $demoRequest = DemoRequest::with('tenant')->findOrFail($id);

        if (!$demoRequest->tenant) {
            return response()->json([
                'success' => false,
                'message' => 'У этого demo-доступа нет созданной организации.',
            ], 422);
        }

        $current = $demoRequest->tenant->limits_json ?? $this->demoSettingsService->getDefaultDemoLimits();
        $demoRequest->tenant->update([
            'limits_json' => array_merge($current, $validated['limits']),
        ]);

        return response()->json([
            'success' => true,
            'data' => [
                'request_id' => $demoRequest->id,
                'limits' => $demoRequest->tenant->fresh()->limits_json,
            ],
        ]);
    }

    public function updateRequest(Request $request, int $id): JsonResponse
    {
        $validated = $request->validate([
            'name' => 'sometimes|string|max:255',
            'company' => 'sometimes|nullable|string|max:255',
            'phone' => 'sometimes|nullable|string|max:32',
            'source' => 'sometimes|nullable|string|max:100',
            'expires_at' => 'sometimes|nullable|date',
        ]);

        $demoRequest = DemoRequest::with('tenant')->findOrFail($id);
        $demoRequest->update(array_filter($validated, fn ($v) => $v !== null));

        if (!empty($validated['expires_at']) && $demoRequest->tenant) {
            $demoRequest->tenant->update([
                'access_expires_at' => $validated['expires_at'],
            ]);
        }

        return response()->json([
            'success' => true,
            'data' => $demoRequest->fresh(['tenant:id,name,slug,limits_json', 'user:id,name,email']),
        ]);
    }

    public function destroy(int $id): JsonResponse
    {
        $demoRequest = DemoRequest::with('tenant')->findOrFail($id);

        if ($demoRequest->tenant) {
            $demoRequest->tenant->update([
                'is_active' => false,
                'access_status' => 'blocked',
            ]);
        }

        $demoRequest->update([
            'status' => DemoRequest::STATUS_REJECTED,
            'reason' => 'admin_deleted',
        ]);

        return response()->json(['success' => true]);
    }

    public function unblock(int $id): JsonResponse
    {
        $demoRequest = DemoRequest::with(['tenant', 'user'])->findOrFail($id);

        if ($demoRequest->tenant) {
            $demoRequest->tenant->update([
                'is_active' => true,
                'access_status' => 'active',
            ]);
        }

        $emailError = null;

        if ($demoRequest->user) {
            $newPassword = Str::password(14, true, true, false, false);

            $expiresAt = $demoRequest->tenant?->access_expires_at?->toISOString()
                ?? now()->addDays($this->demoSettingsService->getDays())->toISOString();

            try {
                Mail::to($demoRequest->user->email)->send(new DemoAccessCredentialsMail(
                    recipientName: $demoRequest->user->name,
                    companyName: $demoRequest->tenant?->name ?? $demoRequest->company ?? '',
                    email: $demoRequest->user->email,
                    temporaryPassword: $newPassword,
                    expiresAt: $expiresAt,
                    frontendUrl: (string) config('demo.frontend_url', config('app.url') . '/chat'),
                    adminUrl: (string) config('demo.admin_url', config('app.url') . '/dashboard/auth'),
                ));
            } catch (Throwable $e) {
                $emailError = $e->getMessage();

                Log::warning('Не удалось отправить письмо пользователю при разблокировке', [
                    'demo_request_id' => $demoRequest->id,
                    'user_email' => $demoRequest->user->email,
                    'error' => $emailError,
                ]);

                $this->notifyManagersOnEmailFailure($demoRequest, $expiresAt, $emailError);
            }
        }

        $demoRequest->update([
            'status' => DemoRequest::STATUS_SENT,
            'reason' => null,
            'email_error' => $emailError,
            'temp_password' => $newPassword ?? null,
        ]);

        return response()->json([
            'success' => true,
            'data' => $demoRequest->fresh(['tenant:id,name,slug,is_active,access_status,limits_json', 'user:id,name,email']),
        ]);
    }

    private function notifyManagersOnEmailFailure(DemoRequest $demoRequest, string $expiresAt, string $errorMessage): void
    {
        $emails = $this->demoSettingsService->getManagerEmails();

        if (empty($emails)) {
            return;
        }

        $mail = new DemoManagerNotificationMail(
            clientName: $demoRequest->user?->name ?? $demoRequest->name ?? '',
            clientEmail: $demoRequest->user?->email ?? $demoRequest->email_normalized ?? '',
            clientPhone: $demoRequest->phone_normalized ?? '',
            companyName: $demoRequest->tenant?->name ?? $demoRequest->company ?? '',
            source: $demoRequest->source ?? 'admin_unblock',
            expiresAt: $expiresAt,
            requestId: $demoRequest->id,
        );

        foreach ($emails as $email) {
            try {
                Mail::to($email)->send($mail);
            } catch (Throwable $e) {
                Log::warning('Не удалось уведомить менеджера об ошибке отправки письма', [
                    'manager_email' => $email,
                    'error' => $e->getMessage(),
                ]);
            }
        }
    }

    public function forceDelete(int $id): JsonResponse
    {
        $demoRequest = DemoRequest::with(['tenant.users', 'user'])->findOrFail($id);

        $tenant = $demoRequest->tenant;
        $userId = $demoRequest->user_id;

        $demoRequest->delete();

        if ($tenant) {
            $tenant->users()->delete();
            $tenant->documents()->delete();
            $tenant->chatHistories()->delete();
            $tenant->telegramBot()->delete();
            $tenant->delete();
        } elseif ($userId) {
            \App\Models\User::where('id', $userId)->delete();
        }

        return response()->json(['success' => true]);
    }

    public function requests(Request $request): JsonResponse
    {
        $perPage = min((int) $request->input('per_page', 20), 100);

        $items = DemoRequest::query()
            ->with(['tenant:id,name,slug,is_active,access_status,limits_json,access_expires_at', 'user:id,name,email'])
            ->orderByDesc('created_at')
            ->paginate($perPage);

        return response()->json([
            'success' => true,
            'data' => $items->items(),
            'meta' => [
                'current_page' => $items->currentPage(),
                'last_page' => $items->lastPage(),
                'total' => $items->total(),
                'per_page' => $items->perPage(),
            ],
        ]);
    }
}
