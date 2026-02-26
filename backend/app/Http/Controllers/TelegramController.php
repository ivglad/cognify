<?php

namespace App\Http\Controllers;

use App\Http\Requests\GetUserTelegramRequest;
use App\Http\Requests\StoreUserTelegramRequest;
use App\Http\Responses\NotExistsResponse;
use App\Http\Resources\Users\TelegramUserResource;
use App\Repositories\UserRepository;
use App\Services\TenantAccessService;

class TelegramController extends Controller
{
    public function __construct(
        private UserRepository $userRepository,
        private TenantAccessService $tenantAccessService,
    ) {}

    /**
     * Регистрация пользователя через Telegram с изоляцией по тенанту.
     * Один Telegram-аккаунт может быть зарегистрирован в нескольких организациях.
     */
    public function register(StoreUserTelegramRequest $request): TelegramUserResource
    {
        $telegramData = $request->getTelegramData();
        $telegramId = (string) $telegramData['id'];
        $tenantId = $request->input('tenant_id');

        $user = $tenantId
            ? $this->userRepository->findByTelegramIdAndTenant($telegramId, $tenantId)
            : $this->userRepository->findByTelegramId($telegramId);

        if (!$user) {
            if ($tenantId) {
                $this->tenantAccessService->assertCanCreateUser((int) $tenantId);
            }

            $user = $this->userRepository->createFromTelegram($telegramData, $tenantId);
        }

        $this->tenantAccessService->assertTenantAccessForUser($user);

        return new TelegramUserResource($user);
    }

    /**
     * Получение информации о пользователе по Telegram ID
     */
    public function getUserInfo(GetUserTelegramRequest $request): TelegramUserResource|NotExistsResponse
    {
        $telegramId = $request->getTelegramId();
        $tenantId = $request->input('tenant_id');

        $user = $tenantId
            ? $this->userRepository->findByTelegramIdAndTenant($telegramId, $tenantId)
            : $this->userRepository->findByTelegramId($telegramId);

        if (!$user) {
            return new NotExistsResponse('Пользователь не найден');
        }

        $this->tenantAccessService->assertTenantAccessForUser($user);

        return new TelegramUserResource($user->load('roles', 'permissions'));
    }
}