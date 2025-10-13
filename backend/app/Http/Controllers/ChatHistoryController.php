<?php

namespace App\Http\Controllers;

use App\Http\Requests\SendMessageRequest;
use App\Http\Resources\Users\ChatHistoryResource;
use App\Repositories\UserRepository;
use App\Repositories\ChatHistoryRepository;
use Illuminate\Http\Request;
use Illuminate\Http\JsonResponse;

class ChatHistoryController extends Controller
{
    public function __construct(
        private UserRepository $userRepository,
        private ChatHistoryRepository $chatHistoryRepository
    ) {}

    public function sendMessage(SendMessageRequest $request): NotExistsResponse
    {
        if ($request->telegram_id) {
            $user = $this->userRepository->findByTelegramId($request->telegram_id);
        } else {
            $user = $this->userRepository->findById($request->user_id);
        }
        
        if (!$user) {
            return new NotExistsResponse("Пользователь не найден");
        }

        $botResponse = $this->generateStaticBotResponse($request->message);

        $chatRecord = $this->chatHistoryRepository->create(
            $user,
            $request->message,
            $botResponse,
            $request->message_type ?? 'text',
            $request->metadata
        );

        return response()->json([
            'success' => true,
            'response' => $botResponse,
            'chat_id' => $chatRecord->id,
            'timestamp' => $chatRecord->created_at->toISOString(),
        ]);
    }

    public function getChatHistory(Request $request): JsonResponse
    {
        $request->validate([
            'telegram_id' => 'required_without:user_id|string',
            'user_id' => 'required_without:telegram_id|integer|exists:users,id',
            'limit' => 'sometimes|integer|min:1|max:100',
            'offset' => 'sometimes|integer|min:0',
        ]);

        if ($request->telegram_id) {
            $user = $this->userRepository->findByTelegramId($request->telegram_id);
        } else {
            $user = $this->userRepository->findById($request->user_id);
        }
        
        if (!$user) {
            return new NotExistsResponse('Пользователь не найден');
        }

        $history = $request->offset 
            ? $this->chatHistoryRepository->getHistoryWithPagination(
                $user, 
                $request->limit ?? 50,
                $request->offset
            )
            : $this->chatHistoryRepository->getUserHistory(
                $user, 
                $request->limit ?? 50
            );

        return ChatHistoryResource::collection($history);
    }

    public function getChatContext(Request $request): NotExistsResponse
    {
        $request->validate([
            'telegram_id' => 'required_without:user_id|string',
            'user_id' => 'required_without:telegram_id|integer|exists:users,id',
            'messages_count' => 'sometimes|integer|min:1|max:50',
        ]);

        if ($request->telegram_id) {
            $user = $this->userRepository->findByTelegramId($request->telegram_id);
        } else {
            $user = $this->userRepository->findById($request->user_id);
        }
        
        if (!$user) {
            return new NotExistsResponse('Пользователь не найден');
        }

        $context = $this->chatHistoryRepository->getRecentChatContext(
            $user, 
            $request->messages_count ?? 10
        );

        return response()->json([
            'success' => true,
            'context' => $context,
        ]);
    }

    public function clearHistory(Request $request): NotExistsResponse
    {
        $request->validate([
            'telegram_id' => 'required_without:user_id|string',
            'user_id' => 'required_without:telegram_id|integer|exists:users,id',
        ]);

        if ($request->telegram_id) {
            $user = $this->userRepository->findByTelegramId($request->telegram_id);
        } else {
            $user = $this->userRepository->findById($request->user_id);
        }
        
        if (!$user) {
            return new NotExistsResponse('Пользователь не найден');
        }

        $deleted = $this->chatHistoryRepository->deleteUserHistory($user);

        return response()->json([
            'success' => $deleted,
            'message' => $deleted ? 'История чата очищена' : 'Не удалось очистить историю',
        ]);
    }

    private function generateStaticBotResponse(string $userMessage): string
    {
        $responses = [
            'привет' => 'Привет! Как дела? Чем могу помочь?',
            'как дела' => 'У меня всё отлично! А у вас как?',
            'что умеешь' => 'Я могу отвечать на ваши вопросы и помогать с различными задачами. В будущем здесь будет подключен настоящий LLM!',
            'пока' => 'До свидания! Обращайтесь, если что-то понадобится!',
        ];

        $lowerMessage = mb_strtolower($userMessage);
        
        foreach ($responses as $key => $response) {
            if (str_contains($lowerMessage, $key)) {
                return $response;
            }
        }

        return 'Спасибо за ваше сообщение! Я получил: "' . $userMessage . '". Скоро здесь будет умный ИИ-помощник!';
    }
}
