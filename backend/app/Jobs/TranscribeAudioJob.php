<?php

namespace App\Jobs;

use App\Facades\Yandex;
use App\Models\ChatHistory;
use Illuminate\Bus\Queueable;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Bus\Dispatchable;
use Illuminate\Queue\InteractsWithQueue;
use Illuminate\Queue\SerializesModels;
use Illuminate\Support\Facades\Log;

class TranscribeAudioJob implements ShouldQueue
{
    use Dispatchable, InteractsWithQueue, Queueable, SerializesModels;

    public int $tries = 3;
    public int $backoff = 10;

    public function __construct(
        private int $chatHistoryId,
    ) {}

    public function handle(): void
    {
        $chatHistory = ChatHistory::find($this->chatHistoryId);

        if (!$chatHistory) {
            Log::warning('TranscribeAudioJob: ChatHistory not found', [
                'id' => $this->chatHistoryId,
            ]);
            return;
        }

        $audioPath = $chatHistory->metadata['audio_path'] ?? null;

        if (!$audioPath) {
            Log::warning('TranscribeAudioJob: No audio_path in metadata', [
                'id' => $this->chatHistoryId,
            ]);
            return;
        }

        Log::info('TranscribeAudioJob: Starting transcription', [
            'id' => $this->chatHistoryId,
            'audio_path' => $audioPath,
        ]);

        $result = Yandex::transcribe($audioPath);

        $metadata = $chatHistory->metadata ?? [];
        $metadata['transcription'] = $result['text'] ?? '';
        $metadata['transcription_error'] = $result['error'] ?? null;
        $metadata['transcription_success'] = $result['success'] ?? false;

        $chatHistory->update([
            'user_message' => $result['success'] ? $result['text'] : $chatHistory->user_message,
            'metadata' => $metadata,
        ]);

        Log::info('TranscribeAudioJob: Completed', [
            'id' => $this->chatHistoryId,
            'success' => $result['success'],
        ]);
    }

    public function failed(\Throwable $exception): void
    {
        Log::error('TranscribeAudioJob: Failed', [
            'id' => $this->chatHistoryId,
            'error' => $exception->getMessage(),
        ]);

        $chatHistory = ChatHistory::find($this->chatHistoryId);
        if ($chatHistory) {
            $metadata = $chatHistory->metadata ?? [];
            $metadata['transcription_error'] = $exception->getMessage();
            $metadata['transcription_success'] = false;
            $chatHistory->update(['metadata' => $metadata]);
        }
    }
}
