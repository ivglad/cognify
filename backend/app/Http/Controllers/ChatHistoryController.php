<?php

namespace App\Http\Controllers;

use App\Http\Requests\SendMessageRequest;
use App\Http\Requests\ClearChatHistoryRequest;
use App\Http\Requests\GetChatContextRequest;
use App\Http\Resources\Users\ChatHistoryResource;
use App\Http\Responses\NotExistsResponse;
use App\Repositories\UserRepository;
use App\Repositories\ChatHistoryRepository;
use App\Services\YandexService;
use Illuminate\Http\Request;
use Illuminate\Http\JsonResponse;

class ChatHistoryController extends Controller
{
    public function __construct(
        private UserRepository $userRepository,
        private ChatHistoryRepository $chatHistoryRepository,
        private YandexService $yandexService
    ) {}

    public function sendMessage(SendMessageRequest $request): JsonResponse  | NotExistsResponse
    {
        if ($request->telegram_id) {
            $user = $this->userRepository->findByTelegramId($request->telegram_id);
        } else {
            $user = $this->userRepository->findById($request->user_id);
        }
        
        if (!$user) {
            return new NotExistsResponse('Пользователь не найден');
        }

        $botResponse = $this->yandexService->generateResponse('', $request->message);
        
        if (!$botResponse) {
            $botResponse = $this->generateStaticBotResponse($request->message);
        }

        $chatRecord = $this->chatHistoryRepository->create(
            $user,
            $request->message,
            $botResponse,
            $request->message_type ?? 'text',
            $request->metadata
        );

        return (new ChatHistoryResource($chatRecord))->response();
    }

    public function getChatHistory(ClearChatHistoryRequest $request): JsonResponse
    {
        if ($request->telegram_id) {
            $user = $this->userRepository->findByTelegramId($request->telegram_id);
        } else {
            $user = $this->userRepository->findById($request->user_id);
        }
        
        if (!$user) {
            return response()->json(['error' => 'Пользователь не найден'], 404);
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

        return response()->json([
            'success' => true,
            'history' => ChatHistoryResource::collection($history),
            'total_messages' => $this->chatHistoryRepository->getUserMessageCount($user),
        ]);
    }

    public function getChatContext(GetChatContextRequest $request): JsonResponse
    {
        if ($request->telegram_id) {
            $user = $this->userRepository->findByTelegramId($request->telegram_id);
        } else {
            $user = $this->userRepository->findById($request->user_id);
        }
        
        if (!$user) {
            return response()->json(['error' => 'Пользователь не найден'], 404);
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

    public function clearHistory(Request $request): JsonResponse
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
            return response()->json(['error' => 'Пользователь не найден'], 404);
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
