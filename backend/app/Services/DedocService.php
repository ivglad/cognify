<?php

namespace App\Services;

use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;

class DedocService
{
    protected string $url;
    protected int $timeout;

    public function __construct()
    {
        $this->url = config('services.dedoc.url', 'http://localhost:1231');
        $this->timeout = config('services.dedoc.timeout', 300);
    }

    public function parse(UploadedFile $file, array $parameters = []): mixed
    {
        try {
            Log::info('Отправка документа на парсинг в Dedoc', [
                'filename' => $file->getClientOriginalName(),
                'size' => $file->getSize(),
                'mime_type' => $file->getMimeType()
            ]);

            $response = Http::withOptions(['timeout' => $this->timeout])
                ->attach('file', $file->get(), $file->getClientOriginalName())
                ->post($this->url . '/upload', $parameters);

            if ($response->successful()) {
                // Определяем формат ответа на основе return_format
                $returnFormat = $parameters['return_format'] ?? 'json';
                
                if ($returnFormat === 'json') {
                    $result = $response->json();
                } else {
                    // Для HTML, plain_text, tree и других форматов возвращаем как строку
                    $result = $response->body();
                }
                
                Log::info('Документ успешно обработан Dedoc', [
                    'filename' => $file->getClientOriginalName(),
                    'response_status' => $response->status(),
                    'return_format' => $returnFormat
                ]);
                return $result;
            }

            Log::error('Ошибка при обработке документа в Dedoc', [
                'filename' => $file->getClientOriginalName(),
                'status' => $response->status(),
                'body' => $response->body()
            ]);

            throw new \Exception("Dedoc API error: " . $response->body());

        } catch (\Exception $e) {
            Log::error('Исключение при работе с Dedoc API', [
                'filename' => $file->getClientOriginalName(),
                'error' => $e->getMessage()
            ]);
            throw $e;
        }
    }

    public function version(): ?string
    {
        try {
            $response = Http::withOptions(['timeout' => 10])->get($this->url . '/version');
            
            if ($response->successful()) return $response->body();

            return null;
        } catch (\Exception $e) {
            Log::warning('Не удалось получить версию Dedoc API: ' . $e->getMessage());
            return null;
        }
    }
}