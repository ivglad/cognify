<?php

namespace App\Http\Controllers;

use App\Http\Requests\SendMessageRequest;
use App\Http\Requests\ClearChatHistoryRequest;
use App\Http\Requests\GetChatContextRequest;
use App\Http\Requests\RagAnswerRequest;
use App\Http\Resources\Users\ChatHistoryResource;
use App\Http\Responses\NotExistsResponse;
use App\Http\Responses\NoContentResponse;
use App\Repositories\UserRepository;
use App\Repositories\ChatHistoryRepository;
use App\Services\RagService;
use Illuminate\Http\Request;
use Illuminate\Http\JsonResponse;

class ChatHistoryController extends Controller
{
    public function __construct(
        private UserRepository $userRepository,
        private ChatHistoryRepository $chatHistoryRepository,
        private RagService $ragService
    ) {}

    public function sendMessage(SendMessageRequest $request): JsonResponse | NotExistsResponse
    {
        if ($request->telegram_id) {
            $user = $this->userRepository->findByTelegramId($request->telegram_id);
        } else {
            $user = $this->userRepository->findById($request->user_id);
        }
        
        if (!$user) {
            return new NotExistsResponse('Пользователь не найден');
        }

        $tenantId = (string) $user->telegram_id;
        
        $result = $this->ragService->answer(
            $request->message,
            $tenantId,
            5
        );

        if (!$result || !isset($result['answer'])) {
            return response()->json([
                'success' => false,
                'message' => 'Не удалось получить ответ от RAG API'
            ], 500);
        }

        $chatRecord = $this->chatHistoryRepository->create(
            $user,
            $request->message,
            $result['answer'],
            $request->message_type ?? 'text',
            [
                'contexts' => $result['contexts'] ?? [],
                'metadata' => $request->metadata
            ]
        );

        return (new ChatHistoryResource($chatRecord))->response();
    }

    public function getChatHistory(ClearChatHistoryRequest $request): JsonResponse | NotExistsResponse
    {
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

        return ChatHistoryResource::collection($history)->response();
    }

    public function getChatContext(GetChatContextRequest $request): JsonResponse | NotExistsResponse
    {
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

        return ChatHistoryResource::collection($context)->response();
    }

    public function clearHistory(Request $request): NoContentResponse | NotExistsResponse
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

        return new NoContentResponse();
    }

    public function answer(RagAnswerRequest $request): JsonResponse | NotExistsResponse
    {
        if ($request->telegram_id) {
            $user = $this->userRepository->findByTelegramId($request->telegram_id);
        } else {
            $user = $this->userRepository->findById($request->user_id);
        }
        
        if (!$user) {
            return new NotExistsResponse('Пользователь не найден');
        }

        $tenantId = (string) $user->telegram_id;
        
        $result = $this->ragService->answer(
            $request->query,
            $tenantId,
            $request->context_limit
        );

        if (!$result) {
            return response()->json([
                'success' => false,
                'message' => 'Не удалось получить ответ от RAG API'
            ], 500);
        }
        
        $chatRecord = $this->chatHistoryRepository->create(
            $user,
            $request->query,
            $result['answer'],
            'rag',
            ['contexts' => $result['contexts'] ?? []]
        );

        return response()->json([
            'success' => true,
            'data' => [
                'chat' => new ChatHistoryResource($chatRecord),
                'contexts' => $result['contexts'] ?? [],
            ]
        ]);
    }

}
