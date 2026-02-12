<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Models\TelegramBot;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class TelegramBotController extends Controller
{
    /**
     * Получить список Telegram ботов с пагинацией
     */
    public function index(Request $request): JsonResponse
    {
        $query = TelegramBot::query()->with('tenant');

        // Фильтр по tenant_id
        if ($tenantId = $request->query('tenant_id')) {
            $query->where('tenant_id', $tenantId);
        }

        // Поиск
        if ($search = $request->query('search')) {
            $query->where('bot_username', 'ilike', "%{$search}%");
        }

        // Сортировка
        $sort = $request->query('sort', '-updated_at');
        $direction = str_starts_with($sort, '-') ? 'desc' : 'asc';
        $column = ltrim($sort, '-');

        $allowedSorts = ['bot_username', 'is_active', 'updated_at'];
        if (in_array($column, $allowedSorts)) {
            $query->orderBy($column, $direction);
        }

        $perPage = min((int) $request->query('per_page', 15), 100);
        $paginated = $query->paginate($perPage);

        $bots = collect($paginated->items())->map(fn($bot) => $this->formatBot($bot));

        return response()->json([
            'success' => true,
            'data' => $bots,
            'meta' => [
                'current_page' => $paginated->currentPage(),
                'last_page' => $paginated->lastPage(),
                'per_page' => $paginated->perPage(),
                'total' => $paginated->total(),
            ],
        ]);
    }

    /**
     * Получить Telegram бота по ID
     */
    public function show(int $id): JsonResponse
    {
        $bot = TelegramBot::with('tenant')->findOrFail($id);

        return response()->json([
            'success' => true,
            'data' => $this->formatBot($bot),
        ]);
    }

    /**
     * Обновить Telegram бота
     */
    public function update(Request $request, int $id): JsonResponse
    {
        $bot = TelegramBot::findOrFail($id);

        $validated = $request->validate([
            'bot_token' => "sometimes|nullable|string|unique:telegram_bots,bot_token,{$id}",
            'bot_username' => 'sometimes|nullable|string|max:255',
            'is_active' => 'sometimes|boolean',
        ], [
            'bot_token.unique' => 'Этот токен уже используется другой организацией. Один бот может быть привязан только к одной организации.',
        ]);

        $bot->update($validated);
        $bot->load('tenant');

        return response()->json([
            'success' => true,
            'data' => $this->formatBot($bot),
        ]);
    }

    /**
     * Сбросить настройки Telegram бота
     */
    public function reset(int $id): JsonResponse
    {
        $bot = TelegramBot::findOrFail($id);
        $bot->reset();
        $bot->load('tenant');

        return response()->json([
            'success' => true,
            'data' => $this->formatBot($bot),
        ]);
    }

    /**
     * Форматировать бота для ответа
     */
    private function formatBot(TelegramBot $bot): array
    {
        return [
            'id' => $bot->id,
            'tenant_id' => $bot->tenant_id,
            'tenant' => $bot->tenant ? [
                'id' => $bot->tenant->id,
                'name' => $bot->tenant->name,
            ] : null,
            'bot_username' => $bot->bot_username,
            'is_active' => $bot->is_active,
            'is_configured' => $bot->isConfigured(),
            'last_error_at' => $bot->last_error_at?->toISOString(),
            'last_error_message' => $bot->last_error_message,
            'updated_at' => $bot->updated_at?->toISOString(),
        ];
    }
}
