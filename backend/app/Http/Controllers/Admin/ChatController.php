<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Models\ChatHistory;
use App\Models\Document;
use Carbon\Carbon;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;

class ChatController extends Controller
{
    /**
     * Получить список чатов (виртуальная группировка по user_id + дате)
     */
    public function index(Request $request): JsonResponse
    {
        $perPage = min((int) $request->query('per_page', 15), 100);
        $page = (int) $request->query('page', 1);
        $tenantId = $request->query('tenant_id');
        $userId = $request->query('user_id');
        $search = $request->query('search');

        // Группируем сообщения по user_id и дате (виртуальные чаты)
        $query = ChatHistory::query()
            ->select([
                DB::raw("CONCAT(user_id, '_', DATE(created_at)) as chat_id"),
                'user_id',
                'tenant_id',
                DB::raw('MIN(user_message) as title'),
                DB::raw('COUNT(*) as messages_count'),
                DB::raw('MAX(created_at) as last_message_at'),
                DB::raw('MIN(created_at) as created_at'),
            ])
            ->groupBy('user_id', 'tenant_id', DB::raw('DATE(created_at)'));

        if ($tenantId) {
            $query->where('tenant_id', $tenantId);
        }

        if ($userId) {
            $query->where('user_id', $userId);
        }

        if ($search) {
            $query->where('user_message', 'ilike', "%{$search}%");
        }

        // Сортировка
        $sort = $request->query('sort', '-last_message_at');
        $direction = str_starts_with($sort, '-') ? 'desc' : 'asc';
        $column = ltrim($sort, '-');

        if (in_array($column, ['last_message_at', 'created_at', 'messages_count'])) {
            $query->orderBy($column, $direction);
        } else {
            $query->orderBy('last_message_at', 'desc');
        }

        // Пагинация вручную
        $total = (clone $query)->get()->count();
        $chats = $query->offset(($page - 1) * $perPage)->limit($perPage)->get();

        // Загружаем пользователей
        $userIds = $chats->pluck('user_id')->unique();
        $users = \App\Models\User::with('tenant')
            ->whereIn('id', $userIds)
            ->get()
            ->keyBy('id');

        $formattedChats = $chats->map(function ($chat) use ($users) {
            $user = $users->get($chat->user_id);
            return [
                'id' => $chat->chat_id,
                'user_id' => $chat->user_id,
                'tenant_id' => $chat->tenant_id,
                'user' => $user ? [
                    'id' => $user->id,
                    'name' => $user->name,
                    'email' => $user->email,
                    'tenant' => $user->tenant ? [
                        'id' => $user->tenant->id,
                        'name' => $user->tenant->name,
                    ] : null,
                ] : null,
                'title' => mb_substr($chat->title ?? '', 0, 100),
                'messages_count' => $chat->messages_count,
                'last_message_at' => $chat->last_message_at,
                'created_at' => $chat->created_at,
                'messages' => [],
            ];
        });

        return response()->json([
            'success' => true,
            'data' => $formattedChats,
            'meta' => [
                'current_page' => $page,
                'last_page' => (int) ceil($total / $perPage),
                'per_page' => $perPage,
                'total' => $total,
            ],
        ]);
    }

    /**
     * Получить чат с сообщениями
     */
    public function show(string $id): JsonResponse
    {
        // ID формат: user_id_YYYY-MM-DD
        $parts = explode('_', $id);
        if (count($parts) < 2) {
            return response()->json(['success' => false, 'message' => 'Invalid chat ID'], 400);
        }

        $userId = (int) $parts[0];
        $date = $parts[1];

        $messages = ChatHistory::with('user.tenant')
            ->where('user_id', $userId)
            ->whereDate('created_at', $date)
            ->orderBy('created_at', 'asc')
            ->get();

        if ($messages->isEmpty()) {
            return response()->json(['success' => false, 'message' => 'Chat not found'], 404);
        }

        $firstMessage = $messages->first();
        $lastMessage = $messages->last();
        $user = $firstMessage->user;

        return response()->json([
            'success' => true,
            'data' => [
                'id' => $id,
                'user_id' => $userId,
                'tenant_id' => $firstMessage->tenant_id,
                'user' => $user ? [
                    'id' => $user->id,
                    'name' => $user->name,
                    'email' => $user->email,
                    'tenant' => $user->tenant ? [
                        'id' => $user->tenant->id,
                        'name' => $user->tenant->name,
                    ] : null,
                ] : null,
                'title' => mb_substr($firstMessage->user_message ?? '', 0, 100),
                'messages_count' => $messages->count(),
                'last_message_at' => $lastMessage->created_at?->toISOString(),
                'created_at' => $firstMessage->created_at?->toISOString(),
                'messages' => $messages->map(fn($m) => [
                    'id' => $m->id,
                    'user_id' => $m->user_id,
                    'tenant_id' => $m->tenant_id,
                    'user_message' => $m->user_message,
                    'bot_response' => $m->bot_response,
                    'message_type' => $m->message_type,
                    'metadata' => $this->enrichMetadataWithDocumentNames($m->metadata),
                    'created_at' => $m->created_at?->toISOString(),
                ]),
            ],
        ]);
    }

    /**
     * Удалить чат (все сообщения за день)
     */
    public function destroy(string $id): JsonResponse
    {
        $parts = explode('_', $id);
        if (count($parts) < 2) {
            return response()->json(['success' => false, 'message' => 'Invalid chat ID'], 400);
        }

        $userId = (int) $parts[0];
        $date = $parts[1];

        $deleted = ChatHistory::where('user_id', $userId)
            ->whereDate('created_at', $date)
            ->delete();

        return response()->json([
            'success' => true,
            'message' => "Удалено {$deleted} сообщений",
        ]);
    }

    /**
     * Массовое удаление чатов
     */
    public function bulkDestroy(Request $request): JsonResponse
    {
        $ids = $request->input('ids', []);
        $totalDeleted = 0;

        foreach ($ids as $id) {
            $parts = explode('_', $id);
            if (count($parts) >= 2) {
                $userId = (int) $parts[0];
                $date = $parts[1];

                $deleted = ChatHistory::where('user_id', $userId)
                    ->whereDate('created_at', $date)
                    ->delete();

                $totalDeleted += $deleted;
            }
        }

        return response()->json([
            'success' => true,
            'message' => "Удалено {$totalDeleted} сообщений",
        ]);
    }

    /**
     * Обогатить metadata названиями документов
     */
    private function enrichMetadataWithDocumentNames(?array $metadata): ?array
    {
        if (!$metadata || empty($metadata['contexts'])) {
            return $metadata;
        }

        // Собираем все document_id
        $documentIds = collect($metadata['contexts'])
            ->pluck('document_id')
            ->filter()
            ->unique()
            ->values()
            ->toArray();

        if (empty($documentIds)) {
            return $metadata;
        }

        // Загружаем документы
        $documents = Document::whereIn('id', $documentIds)
            ->pluck('name', 'id')
            ->toArray();

        // Обогащаем contexts названиями
        $metadata['contexts'] = array_map(function ($ctx) use ($documents) {
            if (isset($ctx['document_id']) && isset($documents[$ctx['document_id']])) {
                $ctx['document_name'] = $documents[$ctx['document_id']];
            }
            return $ctx;
        }, $metadata['contexts']);

        return $metadata;
    }
}
