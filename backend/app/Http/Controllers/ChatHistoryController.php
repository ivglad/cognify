<?php

namespace App\Http\Controllers;

use App\Facades\RAG;
use App\Facades\Yandex;
use App\Http\Requests\SendMessageRequest;
use App\Http\Requests\ClearChatHistoryRequest;
use App\Http\Requests\GetChatContextRequest;
use App\Http\Requests\RagAnswerRequest;
use App\Http\Resources\Users\ChatHistoryResource;
use App\Http\Responses\NotExistsResponse;
use App\Http\Responses\NoContentResponse;
use App\Repositories\UserRepository;
use App\Repositories\ChatHistoryRepository;
use Illuminate\Http\Request;
use Illuminate\Http\JsonResponse;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Facades\Storage;

class ChatHistoryController extends Controller
{
    public function __construct(
        private UserRepository $userRepository,
        private ChatHistoryRepository $chatHistoryRepository,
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

        $documentIds = $request->input('document_ids', []);
        
        $result = RAG::answerSync(
            query: $request->message,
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

        Log::info('RAG answer info', [
            'answer' => $result['answer'],
        ]);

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

        return response()->json([
            'success' => true,
            'data' => [
                'chat' => new ChatHistoryResource($chatRecord),
                'contexts' => $result['contexts'] ?? [],
            ]
        ]);
    }

    public function transcribe(int $id): ChatHistoryResource | NotExistsResponse | JsonResponse
    {
        $chatHistory = $this->chatHistoryRepository->getMessageById($id);

        if (!$chatHistory) {
            return new NotExistsResponse('Сообщение не найдено');
        }

        // Проверяем, что это голосовое сообщение
        if ($chatHistory->message_type !== 'voice') {
            return response()->json([
                'success' => false,
                'message' => 'Это не голосовое сообщение'
            ], 400);
        }

        // Получаем путь к аудио файлу из metadata
        $audioPath = $chatHistory->metadata['audio_path'] ?? null;

        if (!$audioPath) {
            return response()->json([
                'success' => false,
                'message' => 'Путь к аудио файлу не найден'
            ], 400);
        }

        // Проверяем существование файла перед транскрибацией
        // Используем диск 'audio', который настроен на storage/app/audio
        $fullPath = Storage::disk('audio')->path($audioPath);
        if (!file_exists($fullPath)) {
            Log::error('Audio file not found before transcription', [
                'chat_history_id' => $id,
                'audio_path' => $audioPath,
                'full_path' => $fullPath,
                'exists' => file_exists($fullPath),
            ]);
            
            return response()->json([
                'success' => false,
                'message' => "Аудио файл не найден: {$audioPath}"
            ], 404);
        }

        Log::info('Starting transcription', [
            'chat_history_id' => $id,
            'audio_path' => $audioPath,
            'full_path' => $fullPath,
            'file_size' => filesize($fullPath),
            'file_exists' => file_exists($fullPath),
        ]);

        // Выполняем транскрибацию
        // audioPath должен быть в формате "userId/filename.webm" для Python-сервиса
        $transcribeResult = Yandex::transcribe($audioPath);
        
        Log::info('Transcription service response', [
            'chat_history_id' => $id,
            'audio_path' => $audioPath,
            'success' => $transcribeResult['success'] ?? false,
            'error' => $transcribeResult['error'] ?? null,
        ]);
        $transcription = $transcribeResult['text'] ?? '';

        Log::info('Manual audio transcription', [
            'chat_history_id' => $id,
            'audio_path' => $audioPath,
            'success' => $transcribeResult['success'] ?? false,
            'transcription' => $transcription,
        ]);

        // Обновляем metadata с результатами транскрибации
        $metadata = $chatHistory->metadata ?? [];
        $metadata['transcription'] = $transcription;
        $metadata['transcription_success'] = $transcribeResult['success'] ?? false;
        $metadata['transcription_error'] = $transcribeResult['error'] ?? null;

        // Обновляем user_message если транскрибация успешна
        if ($transcribeResult['success'] && $transcription) {
            $chatHistory->update([
                'user_message' => $transcription,
                'metadata' => $metadata,
            ]);
        } else {
            // Обновляем только metadata (но транскрипция все равно там есть)
            $chatHistory->update([
                'metadata' => $metadata,
            ]);
        }

        // Обновляем модель из БД
        $chatHistory->refresh();

        Log::info('Transcription completed', [
            'chat_history_id' => $id,
            'user_message' => $chatHistory->user_message,
            'metadata_transcription' => $chatHistory->metadata['transcription'] ?? null,
            'transcription_success' => $transcribeResult['success'] ?? false,
        ]);

        return new ChatHistoryResource($chatHistory);
    }

}
