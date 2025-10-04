<?php

namespace App\Services;

use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Http;
use RuntimeException;
use Throwable;

class DedocService
{
    private const ENDPOINT_UPLOAD = '/upload';
    private const ENDPOINT_VERSION = '/version';
    private const DEFAULT_RETURN_FORMAT = 'json';

    protected string $url;
    protected int $timeout;

    public function __construct()
    {
        $this->url = rtrim(config('services.dedoc.url', 'http://localhost:1231'), '/');
        $this->timeout = config('services.dedoc.timeout', 300);
    }

    public function parse(UploadedFile $file, array $parameters = []): array|string
    {
        $returnFormat = $parameters['return_format'] ?? self::DEFAULT_RETURN_FORMAT;

        $response = Http::timeout($this->timeout)
            ->attach('file', $file->get(), $file->getClientOriginalName())
            ->post($this->url . self::ENDPOINT_UPLOAD, $parameters);

        if (!$response->successful()) {
            throw new RuntimeException(
                sprintf(
                    'Dedoc API request failed with status %d: %s',
                    $response->status(),
                    $response->body()
                )
            );
        }

        return $returnFormat === 'json' ? $response->json() : $response->body();
    }

    public function version(): ?string
    {
        try {
            $response = Http::timeout(10)->get($this->url . self::ENDPOINT_VERSION);
            return $response->successful() ? $response->body() : null;
        } catch (Throwable $e) {
            // 
            return null;
        }
    }
}