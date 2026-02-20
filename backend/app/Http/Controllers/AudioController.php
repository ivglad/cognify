<?php

namespace App\Http\Controllers;

use App\Enums\ChatMessageType;
use App\Facades\RAG;
use App\Facades\Yandex;
use App\Http\Requests\Audio\StoreAudioRequest;
use App\Http\Requests\Audio\UploadAudioRequest;
use App\Http\Resources\Users\ChatHistoryResource;
use App\Http\Responses\NotExistsResponse;
use App\Repositories\ChatHistoryRepository;
use App\Repositories\UserRepository;
use App\Services\AiUsageService;
use App\Services\LlmSettingsService;
use App\Services\TenantAccessService;
use App\Support\AiUsage;
use App\Services\AudioConverterService;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Facades\Storage;
use Illuminate\Support\Str;
use Symfony\Component\HttpFoundation\StreamedResponse;

class AudioController extends Controller
{
    public function __construct(
        private UserRepository $userRepository,
        private ChatHistoryRepository $chatHistoryRepository,
        private AiUsageService $aiUsageService,
        private AudioConverterService $audioConverter,
        private TenantAccessService $tenantAccessService,
    ) {}

    public function store(StoreAudioRequest $request): ChatHistoryResource|NotExistsResponse
    {
        $user = $this->userRepository->findByTelegramId($request->telegram_id);

        if (!$user) {
            return new NotExistsResponse('Пользователь не найден');
        }

        $this->tenantAccessService->assertCanTranscribe(
            user: $user,
            durationSeconds: is_int($request->duration) ? $request->duration : null,
        );

        $this->tenantAccessService->assertCanUseChat($user);

        $transcribeResult = Yandex::transcribe($request->audio_path);
        $transcription = $transcribeResult['text'] ?? '';

        Log::info('Audio transcription', [
            'audio_path' => $request->audio_path,
            'success' => $transcribeResult['success'] ?? false,
            'transcription' => $transcription,
        ]);

        $botResponse = '';
        $ragResult = null;
        if ($transcription) {
            $tenantId = $user->getTenantIdForRag();
            $llmModels = app(LlmSettingsService::class)->getActiveModels();
            $ragResult = RAG::answerSync($transcription, $tenantId, null, [], [], $llmModels);
            $botResponse = $ragResult['answer'] ?? '';
        }

        $chatHistory = $this->chatHistoryRepository->create(
            user: $user,
            userMessage: $transcription,
            botResponse: $botResponse,
            messageType: ChatMessageType::VOICE->value,
            metadata: [
                'audio_path' => $request->audio_path,
                'duration' => $request->duration,
                'file_size' => $request->file_size,
                'mime_type' => $request->mime_type ?? 'audio/ogg',
                'transcription_success' => $transcribeResult['success'] ?? false,
                'transcription_error' => $transcribeResult['error'] ?? null,
            ],
        );

        $durationSeconds = is_int($request->duration) && $request->duration >= 0 ? $request->duration : null;
        $this->aiUsageService->record(
            service: AiUsage::SERVICE_YANDEX_STT,
            operation: AiUsage::OPERATION_TRANSCRIBE,
            tenantId: $user->tenant_id,
            userId: $user->id,
            requestsCount: 1,
            audioSeconds: $durationSeconds,
            metadata: [
                'chat_history_id' => $chatHistory->id,
                'audio_path' => $request->audio_path,
                'file_size' => $request->file_size,
                'mime_type' => $request->mime_type ?? 'audio/ogg',
                'success' => (bool) ($transcribeResult['success'] ?? false),
            ],
        );

        if (is_array($ragResult)) {
            $usage = $ragResult['usage'] ?? null;
            if (is_array($usage)) {
                $this->aiUsageService->recordFromUsageArray(
                    service: AiUsage::SERVICE_RAG_LLM,
                    operation: AiUsage::OPERATION_ANSWER,
                    tenantId: $user->tenant_id,
                    userId: $user->id,
                    usage: $usage,
                    metadata: [
                        'chat_history_id' => $chatHistory->id,
                        'message_type' => ChatMessageType::VOICE->value,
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
                        'chat_history_id' => $chatHistory->id,
                        'message_type' => ChatMessageType::VOICE->value,
                    ],
                );
            }
        }

        return new ChatHistoryResource($chatHistory);
    }

    public function stream(string $path): StreamedResponse|NotExistsResponse
    {
        // Per-tenant структура: path = {tenant_id}/audio/{telegram_id}/{filename}
        $fullPath = storage_path("app/tenants/{$path}");

        if (!file_exists($fullPath)) {
            Log::warning('Audio file not found', [
                'requested_path' => $path,
                'full_path' => $fullPath,
                'exists' => file_exists($fullPath),
            ]);
            return new NotExistsResponse('Аудио файл не найден');
        }

        $mimeType = mime_content_type($fullPath) ?: 'audio/ogg';

        return response()->stream(function () use ($fullPath) {
            readfile($fullPath);
        }, 200, [
            'Content-Type' => $mimeType,
            'Content-Length' => filesize($fullPath),
            'Accept-Ranges' => 'bytes',
        ]);
    }

    /**
     * Загрузка аудио файла с фронтенда (веб-интерфейса)
     */
    public function upload(UploadAudioRequest $request): ChatHistoryResource|NotExistsResponse
    {
        // Находим пользователя
        if ($request->telegram_id) {
            $user = $this->userRepository->findByTelegramId($request->telegram_id);
        } else {
            $user = $this->userRepository->findById($request->user_id);
        }

        if (!$user) {
            return new NotExistsResponse('Пользователь не найден');
        }

        $this->tenantAccessService->assertTenantAccessForUser($user);

        // Сохраняем файл
        $file = $request->file('audio');
        $userId = $user->telegram_id ?? $user->id;
        $originalExtension = $file->getClientOriginalExtension() ?: 'webm';
        $tempFileName = Str::uuid() . '.' . $originalExtension;
        $tempRelativePath = "{$userId}/{$tempFileName}";

        // Сохраняем исходный файл во временное место
        // Используем диск 'audio', который настроен на storage/app/audio
        $tempSavedPath = Storage::disk('audio')->putFileAs("{$userId}", $file, $tempFileName);
        
        // Проверяем, что файл действительно сохранился
        $tempFullPath = Storage::disk('audio')->path($tempSavedPath);
        if (!file_exists($tempFullPath)) {
            Log::error('Audio file not found after save', [
                'saved_path' => $tempSavedPath,
                'full_path' => $tempFullPath,
                'userId' => $userId,
            ]);
            return new NotExistsResponse('Не удалось сохранить аудио файл', 500);
        }

        // Определяем финальный путь для OGG файла
        $oggFileName = Str::uuid() . '.ogg';
        $oggRelativePath = "{$userId}/{$oggFileName}";

        // Конвертируем в OGG (метод сам определит, нужно ли конвертировать или просто переместить)
        $finalPath = $this->audioConverter->convertToOgg($tempFullPath, $oggRelativePath);
        
        if (!$finalPath) {
            // Конвертация не удалась - сохраняем файл как есть
            // Это fallback на случай, если FFmpeg недоступен
            Log::warning('Audio conversion failed, saving original file', [
                'temp_path' => $tempSavedPath,
                'source_mime' => $this->audioConverter->getMimeType($tempFullPath),
            ]);
            
            // Переименовываем файл в .ogg расширение (даже если это WebM)
            // Это нужно для совместимости с Yandex SpeechKit
            $finalPath = $oggRelativePath;
            $finalFullPath = Storage::disk('audio')->path($finalPath);
            $outputDir = dirname($finalFullPath);
            
            if (!is_dir($outputDir)) {
                mkdir($outputDir, 0755, true);
            }
            
            // Копируем файл с новым именем
            if (copy($tempFullPath, $finalFullPath)) {
                // Удаляем временный файл
                if (file_exists($tempFullPath)) {
                    unlink($tempFullPath);
                }
                
                // Проверяем, является ли сохраненный файл валидным OGG
                $isValidOgg = $this->audioConverter->validateOggFile($finalFullPath);
                
                if (!$isValidOgg) {
                    Log::error('Saved file is not a valid OGG format - transcription may fail', [
                        'original' => $tempSavedPath,
                        'saved_as' => $finalPath,
                        'source_mime' => $this->audioConverter->getMimeType($finalFullPath),
                    ]);
                }
                
                Log::info('Original file saved as fallback', [
                    'original' => $tempSavedPath,
                    'saved_as' => $finalPath,
                    'is_valid_ogg' => $isValidOgg,
                ]);
            } else {
                // Если копирование не удалось, используем исходный файл
                $finalPath = $tempSavedPath;
                Log::warning('Failed to copy file, using original', [
                    'path' => $tempSavedPath,
                ]);
            }
        }

        // Удаляем исходный файл если он был перемещен/скопирован
        // (convertToOgg сам перемещает OGG файлы, но для не-OGG файлов исходный остается)
        if ($tempSavedPath !== $finalPath && file_exists($tempFullPath)) {
            unlink($tempFullPath);
            Log::info('Original audio file deleted after processing', [
                'deleted' => $tempFullPath,
                'final' => Storage::disk('audio')->path($finalPath),
            ]);
        }

        $finalFullPath = Storage::disk('audio')->path($finalPath);
        $metadataPath = $finalPath;

        $duration = $request->input('duration', 0);
        $fileSize = file_exists($finalFullPath) ? filesize($finalFullPath) : $file->getSize();
        
        // Определяем mime_type - если файл был конвертирован, это OGG, иначе исходный тип
        $finalMimeType = $this->audioConverter->getMimeType($finalFullPath);
        $mimeType = $finalMimeType ?: 'audio/ogg'; // По умолчанию OGG
        
        // Парсим waveform из JSON строки
        $waveform = [];
        $waveformInput = $request->input('waveform');
        if ($waveformInput) {
            if (is_string($waveformInput)) {
                $decoded = json_decode($waveformInput, true);
                $waveform = is_array($decoded) ? $decoded : [];
            } elseif (is_array($waveformInput)) {
                $waveform = $waveformInput;
            }
        }

        Log::info('Audio uploaded from web', [
            'user_id' => $user->id,
            'telegram_id' => $user->telegram_id,
            'userId_used' => $userId,
            'original_file' => $tempSavedPath,
            'final_path' => $metadataPath,
            'full_path' => $finalFullPath,
            'file_exists' => file_exists($finalFullPath),
            'duration' => $duration,
            'file_size' => $fileSize,
            'mime_type' => $mimeType,
            'waveform_length' => count($waveform),
        ]);

        // Создаем запись в БД БЕЗ транскрибации (пользователь нажмет кнопку транскрибации сам)
        // Используем metadataPath, который соответствует реальному пути файла
        $chatHistory = $this->chatHistoryRepository->create(
            user: $user,
            userMessage: '', // Пусто пока не транскрибировано
            botResponse: '', // Пусто пока нет транскрипции
            messageType: ChatMessageType::VOICE->value,
            metadata: [
                'audio_path' => $metadataPath, // Используем путь, соответствующий сохраненному файлу
                'duration' => $duration,
                'file_size' => $fileSize,
                'mime_type' => $mimeType,
                'waveform' => $waveform,
                'transcription_success' => null, // Еще не транскрибировано
            ],
        );

        return new ChatHistoryResource($chatHistory);
    }
}
