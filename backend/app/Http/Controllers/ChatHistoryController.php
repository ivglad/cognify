<?php

namespace App\Http\Controllers;

use App\Facades\RAG;
use App\Facades\Yandex;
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
use App\Services\LlmSettingsService;
use App\Services\TenantAccessService;
use App\Support\AiUsage;
use App\Services\AudioConverterService;
use Illuminate\Http\Request;
use Illuminate\Http\JsonResponse;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Facades\Storage;

class ChatHistoryController extends Controller
{
    public function __construct(
        private UserRepository $userRepository,
        private ChatHistoryRepository $chatHistoryRepository,
        private AiUsageService $aiUsageService,
        private AudioConverterService $audioConverter,
        private TenantAccessService $tenantAccessService,
    ) {}

    public function sendMessage(SendMessageRequest $request): JsonResponse|NotExistsResponse
    {
        $user = auth('sanctum')->user() ?? auth()->user();

        if (!$user) {
            $tenantId = $request->input('tenant_id');

            if ($request->telegram_id) {
                $user = $tenantId
                    ? $this->userRepository->findByTelegramIdAndTenant($request->telegram_id, $tenantId)
                    : $this->userRepository->findByTelegramId($request->telegram_id);
            } elseif ($request->user_id) {
                $user = $this->userRepository->findById($request->user_id);
            }
        }

        if (!$user) {
            if ($request->telegram_id) {
                return response()->json([
                    'success' => false,
                    'message' => 'Пользователь не найден. Используйте /start для регистрации.'
                ]);
            }
            return new NotExistsResponse('Пользователь не найден. Используйте /start для регистрации.');
        }

        $this->tenantAccessService->assertCanUseChat($user);

        $documentIds = $request->input('document_ids', []);
        $tenantId = $user->getTenantIdForRag();
        
        // Получаем последние 6 сообщений для контекста (3 пары вопрос-ответ)
        $history = $this->chatHistoryRepository->getRecentChatContext($user, 3);

        $llmModels = app(LlmSettingsService::class)->getActiveModels();

        try {
            $result = RAG::answerSync(
                $request->message,
                $tenantId,
                null,
                $documentIds,
                $history,
                $llmModels
            );
        } catch (\Throwable $e) {
            Log::error('RAG Error', [
                'error' => $e->getMessage(),
                'user_id' => $user->id,
                'tenant_id' => $tenantId
            ]);
            
            return response()->json([
                'success' => false,
                'message' => 'Ошибка взаимодействия с AI сервисом'
            ], 500);
        }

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

        Log::info('RAG answer sent', [
            'user_id' => $user->id,
            'answer_length' => strlen($result['answer']),
        ]);

        return (new ChatHistoryResource($chatRecord))->response();
    }

    public function getChatHistory(GetChatHistoryRequest $request): JsonResponse | NotExistsResponse
    {
        Log::info('getChatHistory request', $request->all());
        
        $user = auth()->user();
        $tenantId = $request->input('tenant_id');

        if (!$user) {
            if ($request->telegram_id) {
                $user = $tenantId
                    ? $this->userRepository->findByTelegramIdAndTenant($request->telegram_id, (int) $tenantId)
                    : $this->userRepository->findByTelegramId($request->telegram_id);
            } elseif ($request->user_id) {
                $user = $this->userRepository->findById($request->user_id);
            }
        }
        
        if (!$user) {
            return new NotExistsResponse('Пользователь не найден');
        }

        $this->tenantAccessService->assertTenantAccessForUser($user);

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
        $tenantId = $request->input('tenant_id');

        if (!$user) {
            if ($request->telegram_id) {
                $user = $tenantId
                    ? $this->userRepository->findByTelegramIdAndTenant($request->telegram_id, (int) $tenantId)
                    : $this->userRepository->findByTelegramId($request->telegram_id);
            } elseif ($request->user_id) {
                $user = $this->userRepository->findById($request->user_id);
            }
        }
        
        if (!$user) {
            return new NotExistsResponse('Пользователь не найден');
        }

        $this->tenantAccessService->assertTenantAccessForUser($user);

        $context = $this->chatHistoryRepository->getRecentChatContext(
            $user, 
            $request->messages_count ?? 10
        );

        return ChatHistoryResource::collection($context)->response();
    }

    public function clearHistory(Request $request): NoContentResponse | NotExistsResponse
    {
        $user = auth()->user();
        $tenantId = $request->input('tenant_id');

        if (!$user) {
            $request->validate([
                'telegram_id' => 'required_without:user_id|string',
                'user_id' => 'required_without:telegram_id|integer|exists:users,id',
            ]);

            if ($request->telegram_id) {
                $user = $tenantId
                    ? $this->userRepository->findByTelegramIdAndTenant($request->telegram_id, (int) $tenantId)
                    : $this->userRepository->findByTelegramId($request->telegram_id);
            } elseif ($request->user_id) {
                $user = $this->userRepository->findById($request->user_id);
            }
        }
        
        if (!$user) {
            return new NotExistsResponse('Пользователь не найден');
        }

        $this->tenantAccessService->assertTenantAccessForUser($user);

        $this->chatHistoryRepository->deleteUserHistory($user);

        return new NoContentResponse();
    }

    public function answer(RagAnswerRequest $request): JsonResponse | NotExistsResponse
    {
        $user = auth()->user();
        $tenantId = $request->input('tenant_id');

        if (!$user) {
            if ($request->telegram_id) {
                $user = $tenantId
                    ? $this->userRepository->findByTelegramIdAndTenant($request->telegram_id, (int) $tenantId)
                    : $this->userRepository->findByTelegramId($request->telegram_id);
            } elseif ($request->user_id) {
                $user = $this->userRepository->findById($request->user_id);
            }
        }
        
        if (!$user) {
            return new NotExistsResponse('Пользователь не найден');
        }

        $this->tenantAccessService->assertCanUseChat($user);

        // tenant_id берём из User согласно multi-tenant плану
        $tenantId = $user->getTenantIdForRag();
        
        // Получаем последние 6 сообщений для контекста (3 пары вопрос-ответ)
        $history = $this->chatHistoryRepository->getRecentChatContext($user, 3);

        $llmModels = app(LlmSettingsService::class)->getActiveModels();
        $result = RAG::answerSync(
            $request->query,
            $tenantId,
            $request->context_limit,
            [],
            $history,
            $llmModels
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

    public function transcribe(int $id): ChatHistoryResource | NotExistsResponse | JsonResponse
    {
        $chatHistory = $this->chatHistoryRepository->getMessageById($id);

        if (!$chatHistory) {
            return new NotExistsResponse('Сообщение не найдено');
        }

        $user = $chatHistory->user ?? $this->userRepository->findById($chatHistory->user_id);
        if (!$user) {
            return new NotExistsResponse('Пользователь не найден');
        }

        $durationSeconds = is_numeric($chatHistory->metadata['duration'] ?? null)
            ? (int) $chatHistory->metadata['duration']
            : null;

        $this->tenantAccessService->assertCanTranscribe($user, $durationSeconds);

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

        // Валидируем OGG файл перед транскрибацией
        if (!$this->audioConverter->validateOggFile($fullPath)) {
            Log::warning('Audio file is not a valid OGG format, attempting to reconvert', [
                'chat_history_id' => $id,
                'audio_path' => $audioPath,
                'full_path' => $fullPath,
            ]);

            // Пытаемся переконвертировать файл (принудительно, даже если он имеет расширение .ogg)
            Log::info('Attempting to force reconvert audio file', [
                'chat_history_id' => $id,
                'audio_path' => $audioPath,
                'full_path' => $fullPath,
                'file_exists' => file_exists($fullPath),
                'file_size_before' => file_exists($fullPath) ? filesize($fullPath) : 0,
                'is_readable' => file_exists($fullPath) ? is_readable($fullPath) : false,
                'mime_type' => file_exists($fullPath) ? mime_content_type($fullPath) : null,
            ]);
            
            // Проверяем, что файл читаемый
            if (!is_readable($fullPath)) {
                Log::error('Audio file is not readable', [
                    'chat_history_id' => $id,
                    'audio_path' => $audioPath,
                    'full_path' => $fullPath,
                    'permissions' => file_exists($fullPath) ? substr(sprintf('%o', fileperms($fullPath)), -4) : null,
                ]);
                
                return response()->json([
                    'success' => false,
                    'message' => 'Аудио файл недоступен для чтения. Проверьте права доступа к файлу.'
                ], 400);
            }
            
            // Проверяем доступность FFmpeg ПЕРЕД попыткой конвертации
            $ffmpegPath = $this->audioConverter->getFfmpegPath();
            if (!$ffmpegPath) {
                Log::error('FFmpeg is not available before conversion attempt', [
                    'chat_history_id' => $id,
                    'audio_path' => $audioPath,
                    'disabled_functions' => ini_get('disable_functions'),
                ]);
                
                return response()->json([
                    'success' => false,
                    'message' => 'FFmpeg недоступен на сервере. Обратитесь к администратору.'
                ], 500);
            }
            
            Log::info('FFmpeg is available, proceeding with conversion', [
                'chat_history_id' => $id,
                'ffmpeg_path' => $ffmpegPath,
            ]);
            
            $reconvertedPath = $this->audioConverter->convertToOgg($fullPath, $audioPath, true);
            
            if (!$reconvertedPath) {
                Log::error('Failed to reconvert audio file', [
                    'chat_history_id' => $id,
                    'audio_path' => $audioPath,
                    'full_path' => $fullPath,
                    'file_exists' => file_exists($fullPath),
                    'file_size' => file_exists($fullPath) ? filesize($fullPath) : 0,
                    'mime_type' => file_exists($fullPath) ? mime_content_type($fullPath) : null,
                    'ffmpeg_path' => $ffmpegPath,
                ]);
                
                return response()->json([
                    'success' => false,
                    'message' => 'Не удалось конвертировать аудио файл в формат OGG. Файл поврежден или имеет неподдерживаемый формат. Проверьте логи сервера для деталей.'
                ], 400);
            }

            // Обновляем путь (может быть тот же, но файл был перезаписан)
            $audioPath = $reconvertedPath;
            $fullPath = Storage::disk('audio')->path($audioPath);
            
            // Обновляем metadata с путем (даже если он не изменился, файл был переконвертирован)
            $metadata = $chatHistory->metadata ?? [];
            $metadata['audio_path'] = $audioPath;
            $chatHistory->update(['metadata' => $metadata]);
            
            Log::info('Audio file reconverted, checking validation', [
                'chat_history_id' => $id,
                'audio_path' => $audioPath,
                'full_path' => $fullPath,
                'file_exists' => file_exists($fullPath),
                'file_size_after' => file_exists($fullPath) ? filesize($fullPath) : 0,
            ]);

            // Проверяем еще раз после конвертации
            if (!$this->audioConverter->validateOggFile($fullPath)) {
                Log::error('Audio file is still not valid OGG after reconversion', [
                    'chat_history_id' => $id,
                    'audio_path' => $audioPath,
                ]);
                
                return response()->json([
                    'success' => false,
                    'message' => 'Не удалось создать корректный OGG файл. Пожалуйста, попробуйте загрузить файл заново.'
                ], 400);
            }

            Log::info('Audio file successfully reconverted to valid OGG', [
                'chat_history_id' => $id,
                'audio_path' => $audioPath,
            ]);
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
        $botResponse = '';
        if ($transcribeResult['success'] && $transcription) {
            $this->tenantAccessService->assertCanUseChat($user);

            // Получаем ответ от RAG на транскрибированный текст
            Log::info('Getting RAG answer for transcription', [
                'chat_history_id' => $id,
                'transcription' => $transcription,
            ]);
            
            $llmModels = app(LlmSettingsService::class)->getActiveModels();
            $ragResult = RAG::answerSync(
                $transcription,
                $chatHistory->getTenantIdForRag(),
                null,
                [],
                [],
                $llmModels
            );
            $botResponse = $ragResult['answer'] ?? '';
            
            Log::info('RAG answer received', [
                'chat_history_id' => $id,
                'bot_response_length' => strlen($botResponse),
            ]);
            
            $chatHistory->update([
                'user_message' => $transcription,
                'bot_response' => $botResponse,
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
            'bot_response' => $chatHistory->bot_response,
            'metadata_transcription' => $chatHistory->metadata['transcription'] ?? null,
            'transcription_success' => $transcribeResult['success'] ?? false,
        ]);

        return new ChatHistoryResource($chatHistory);
    }


}
