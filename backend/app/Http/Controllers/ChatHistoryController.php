<?php

namespace App\Http\Controllers;

use App\Facades\RAG;
use App\Http\Requests\SendMessageRequest;
use App\Http\Requests\ClearChatHistoryRequest;
use App\Http\Requests\GetChatContextRequest;
use App\Http\Requests\GetChatHistoryRequest;
use App\Http\Requests\RagAnswerRequest;
use App\Http\Resources\Users\ChatHistoryResource;
use App\Http\Responses\NotExistsResponse;
use App\Http\Responses\NoContentResponse;
use App\Repositories\UserRepository;
use App\Repositories\ChatHistoryRepository;
use App\Services\AiUsageService;
use App\Support\AiUsage;
use Illuminate\Http\Request;
use Illuminate\Http\JsonResponse;
use Illuminate\Support\Facades\Log;

class ChatHistoryController extends Controller
{
    public function __construct(
        private UserRepository $userRepository,
        private ChatHistoryRepository $chatHistoryRepository,
        private AiUsageService $aiUsageService,
    ) {}

    public function sendMessage(SendMessageRequest $request): JsonResponse | NotExistsResponse
    {
        $user = auth()->user();

        if (!$user) {
            if ($request->telegram_id) {
                $user = $this->userRepository->findByTelegramId($request->telegram_id);
            } elseif ($request->user_id) {
                $user = $this->userRepository->findById($request->user_id);
            }
        }
        
        if (!$user) {
            return new NotExistsResponse('Пользователь не найден');
        }

        $documentIds = $request->input('document_ids', []);
        $tenantId = $user->getTenantIdForRag();
        
        $result = RAG::answerSync(
            query: $request->message,
            tenantId: $tenantId,
            documentIds: $documentIds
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

        $usage = $result['usage'] ?? null;
        if (is_array($usage)) {
            $this->aiUsageService->recordFromUsageArray(
                service: AiUsage::SERVICE_RAG_LLM,
                operation: AiUsage::OPERATION_ANSWER,
                tenantId: $user->tenant_id,
                userId: $user->id,
                usage: $usage,
                metadata: [
                    'chat_history_id' => $chatRecord->id,
                ],
            );
        } else {
            $this->aiUsageService->record(
                service: AiUsage::SERVICE_RAG_LLM,
                operation: AiUsage::OPERATION_ANSWER,
                tenantId: $user->tenant_id,
                userId: $user->id,
                requestsCount: 1,
                metadata: [
                    'chat_history_id' => $chatRecord->id,
                ],
            );
        }

        Log::info('RAG answer info', [
            'answer' => $result['answer'],
        ]);

        return (new ChatHistoryResource($chatRecord))->response();
    }

    public function getChatHistory(GetChatHistoryRequest $request): JsonResponse | NotExistsResponse
    {
        Log::info('getChatHistory request', $request->all());
        
        $user = auth()->user();

        if (!$user) {
            if ($request->telegram_id) {
                $user = $this->userRepository->findByTelegramId($request->telegram_id);
            } elseif ($request->user_id) {
                $user = $this->userRepository->findById($request->user_id);
            }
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
        $user = auth()->user();

        if (!$user) {
            if ($request->telegram_id) {
                $user = $this->userRepository->findByTelegramId($request->telegram_id);
            } elseif ($request->user_id) {
                $user = $this->userRepository->findById($request->user_id);
            }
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
        $user = auth()->user();

        if (!$user) {
            $request->validate([
                'telegram_id' => 'required_without:user_id|string',
                'user_id' => 'required_without:telegram_id|integer|exists:users,id',
            ]);

            if ($request->telegram_id) {
                $user = $this->userRepository->findByTelegramId($request->telegram_id);
            } elseif ($request->user_id) {
                $user = $this->userRepository->findById($request->user_id);
            }
        }
        
        if (!$user) {
            return new NotExistsResponse('Пользователь не найден');
        }

        $deleted = $this->chatHistoryRepository->deleteUserHistory($user);

        return new NoContentResponse();
    }

    public function answer(RagAnswerRequest $request): JsonResponse | NotExistsResponse
    {
        $user = auth()->user();

        if (!$user) {
            if ($request->telegram_id) {
                $user = $this->userRepository->findByTelegramId($request->telegram_id);
            } elseif ($request->user_id) {
                $user = $this->userRepository->findById($request->user_id);
            }
        }
        
        if (!$user) {
            return new NotExistsResponse('Пользователь не найден');
        }

        // tenant_id берём из User согласно multi-tenant плану
        $tenantId = $user->getTenantIdForRag();
        
        $result = RAG::answerSync(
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

        $usage = $result['usage'] ?? null;
        if (is_array($usage)) {
            $this->aiUsageService->recordFromUsageArray(
                service: AiUsage::SERVICE_RAG_LLM,
                operation: AiUsage::OPERATION_ANSWER,
                tenantId: $user->tenant_id,
                userId: $user->id,
                usage: $usage,
                metadata: [
                    'chat_history_id' => $chatRecord->id,
                ],
            );
        } else {
            $this->aiUsageService->record(
                service: AiUsage::SERVICE_RAG_LLM,
                operation: AiUsage::OPERATION_ANSWER,
                tenantId: $user->tenant_id,
                userId: $user->id,
                requestsCount: 1,
                metadata: [
                    'chat_history_id' => $chatRecord->id,
                ],
            );
        }

        return response()->json([
            'success' => true,
            'data' => [
                'chat' => new ChatHistoryResource($chatRecord),
                'contexts' => $result['contexts'] ?? [],
            ]
        ]);
    }

}
