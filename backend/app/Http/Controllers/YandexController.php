<?php

namespace App\Http\Controllers;

use App\Services\YandexService;
use App\Http\Requests\YandexGenerateRequest;
use App\Http\Resources\YandexResponseResource;
use Illuminate\Http\JsonResponse;
use Illuminate\Support\Facades\Log;

class YandexController extends Controller
{
    public function __construct(
        private YandexService $yandexService
    ) {}

    /**
     * Generate response using YandexGPT
     */
    public function generate(YandexGenerateRequest $request): JsonResponse
    {
        try {
            $context = $request->input('context', '');
            $message = $request->input('message');

            $response = $this->yandexService->generateResponse($context, $message);

            if (!$response) {
                return response()->json([
                    'success' => false,
                    'message' => 'Failed to generate response from YandexGPT'
                ], 500);
            }

            return response()->json([
                'success' => true,
                'data' => new YandexResponseResource([
                    'response' => $response,
                    'message' => $message,
                    'context' => $context
                ])
            ]);

        } catch (\Exception $e) {
            Log::error('YandexController generate error: ' . $e->getMessage());
            
            return response()->json([
                'success' => false,
                'message' => 'Internal server error'
            ], 500);
        }
    }

    /**
     * Get YandexGPT service status
     */
    public function status(): JsonResponse
    {
        try {
            $config = [
                'api_key_configured' => !empty(config('services.yandex.api_key')),
                'folder_id_configured' => !empty(config('services.yandex.folder_id')),
                'url_configured' => !empty(config('services.yandex.url')),
            ];

            $isConfigured = $config['api_key_configured'] && 
                           $config['folder_id_configured'] && 
                           $config['url_configured'];

            return response()->json([
                'success' => true,
                'data' => [
                    'service' => 'YandexGPT',
                    'configured' => $isConfigured,
                    'config' => $config
                ]
            ]);

        } catch (\Exception $e) {
            Log::error('YandexController status error: ' . $e->getMessage());
            
            return response()->json([
                'success' => false,
                'message' => 'Internal server error'
            ], 500);
        }
    }
}