<?php

namespace App\Repositories;

use App\Models\ChatHistory;
use App\Models\User;
use Illuminate\Database\Eloquent\Collection;

class ChatHistoryRepository
{
    public function create(
        User $user,
        string $userMessage,
        string $botResponse,
        string $messageType = 'text',
        array $metadata = null
    ): ChatHistory {
        return ChatHistory::create([
            'user_id' => $user->id,
            'tenant_id' => $user->tenant_id,
            'user_message' => $userMessage,
            'bot_response' => $botResponse,
            'message_type' => $messageType,
            'metadata' => $metadata,
        ]);
    }

    public function getUserHistory(User $user, int $limit = 50): Collection
    {
        return $user->chatHistory()
            ->orderBy('created_at', 'desc')
            ->limit($limit)
            ->get();
    }

    public function getRecentMessages(User $user, int $messagesCount = 10): Collection
    {
        return $user->chatHistory()
            ->orderBy('created_at', 'desc')
            ->limit($messagesCount)
            ->get()
            ->reverse()
            ->values();
    }

    public function deleteUserHistory(User $user): bool
    {
        return $user->chatHistory()->delete();
    }

    public function getHistoryWithPagination(User $user, int $limit = 50, int $offset = 0): Collection
    {
        return $user->chatHistory()
            ->orderBy('created_at', 'desc')
            ->offset($offset)
            ->limit($limit)
            ->get();
    }

    public function getMessageById(int $id): ?ChatHistory
    {
        return ChatHistory::find($id);
    }

    public function getUserMessageCount(User $user): int
    {
        return $user->chatHistory()->count();
    }

    public function getRecentChatContext(User $user, int $messagesCount = 10): array
    {
        $recentMessages = $this->getRecentMessages($user, $messagesCount);

        $context = [];
        foreach ($recentMessages as $message) {
            $context[] = [
                'role' => 'user',
                'content' => $message->user_message,
                'timestamp' => $message->created_at->toISOString(),
            ];
            $context[] = [
                'role' => 'assistant',
                'content' => $message->bot_response,
                'timestamp' => $message->created_at->toISOString(),
            ];
        }

        return $context;
    }
}