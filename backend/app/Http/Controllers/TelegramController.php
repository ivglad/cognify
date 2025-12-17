<?php

namespace App\Http\Controllers;

use App\Http\Requests\GetUserTelegramRequest;
use App\Http\Requests\StoreUserTelegramRequest;
use App\Http\Responses\NotExistsResponse;
use App\Http\Resources\Users\TelegramUserResource;
use App\Repositories\UserRepository;

class TelegramController extends Controller
{
    public function __construct(
        private UserRepository $userRepository
    ) {}

    public function register(StoreUserTelegramRequest $request): TelegramUserResource
    {
        $telegramData = $request->getTelegramData();
        $telegramId = (string) $telegramData['id'];
        $tenantId = $request->input('tenant_id');
        
        $user = $this->userRepository->findByTelegramId($telegramId);
        
        if (!$user) {
            $user = $this->userRepository->createFromTelegram($telegramData, $tenantId);
        }

        return new TelegramUserResource($user);
    }

    public function getUserInfo(GetUserTelegramRequest $request): TelegramUserResource | NotExistsResponse
    {
        $user = $this->userRepository->findByTelegramId($request->getTelegramId());

        if (!$user) {
            return new NotExistsResponse("Пользователь не найден");
        }

        return new TelegramUserResource($user->load('roles', 'permissions'));
    }
}