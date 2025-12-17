<?php

namespace App\Http\Controllers;

use App\Models\TelegramBot;
use Illuminate\Http\JsonResponse;

class TelegramBotController extends Controller
{
    /**
     * Получить список активных ботов для Python сервиса
     */
    public function getActiveBots(): JsonResponse
    {
        $bots = TelegramBot::query()
            ->where('is_active', true)
            ->whereNotNull('bot_token')
            ->with('tenant:id,slug')
            ->get()
            ->map(fn (TelegramBot $bot) => [
                'id' => $bot->id,
                'tenant_id' => $bot->tenant_id,
                'tenant_slug' => $bot->tenant->slug,
                'token' => $bot->bot_token,
                'username' => $bot->bot_username,
                'webhook_secret' => $bot->webhook_secret,
            ]);

        return response()->json([
            'success' => true,
            'data' => $bots,
        ]);
    }

    /**
     * Обновить статус бота (вызывается из Python)
     */
    public function updateStatus(TelegramBot $telegramBot): JsonResponse
    {
        $validated = request()->validate([
            'is_active' => 'sometimes|boolean',
            'bot_username' => 'sometimes|string|nullable',
            'error_message' => 'sometimes|string|nullable',
        ]);

        if (isset($validated['error_message'])) {
            $telegramBot->deactivateWithError($validated['error_message']);
        } else {
            $telegramBot->update([
                'is_active' => $validated['is_active'] ?? $telegramBot->is_active,
                'bot_username' => $validated['bot_username'] ?? $telegramBot->bot_username,
                'last_error_at' => null,
                'last_error_message' => null,
            ]);
        }

        return response()->json([
            'success' => true,
            'data' => $telegramBot->fresh(),
        ]);
    }
}
