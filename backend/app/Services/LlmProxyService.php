<?php

namespace App\Services;

use App\Models\LlmProxyModel;
use App\Models\LlmRoutingProfile;
use Carbon\Carbon;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;

class LlmProxyService
{
    private const TIMEOUT_SECONDS = 10;

    /**
     * Синхронизация моделей из LLM Proxy
     * Обновляет статусы моделей и отключает маршруты для недоступных
     */
    public function syncModels(): void
    {
        $models = $this->fetchModels();

        if (empty($models)) {
            Log::warning('LLM Proxy не вернул список моделей');
            return;
        }

        $now = Carbon::now();
        $availableNames = [];

        // Сначала помечаем все модели как недоступные
        LlmProxyModel::query()->update([
            'status' => 'unavailable',
        ]);

        foreach ($models as $model) {
            $name = $model['name'];
            $availableNames[] = $name;

            LlmProxyModel::query()->updateOrCreate(
                ['name' => $name],
                [
                    'status' => 'available',
                    'metadata' => $model['metadata'],
                    'last_seen_at' => $now,
                ]
            );
        }

        // Отключаем маршруты для недоступных моделей
        $this->disableRoutesForUnavailableModels($availableNames);
    }

    /**
     * Отключает маршруты для моделей, которые больше недоступны
     *
     * @param array<string> $availableNames Имена доступных моделей
     */
    private function disableRoutesForUnavailableModels(array $availableNames): void
    {
        $affectedCount = LlmRoutingProfile::query()
            ->where('is_enabled', true)
            ->where('provider_type', LlmRoutingProfile::PROVIDER_TYPE_PROXY)
            ->whereNotIn('model_name', $availableNames)
            ->update(['is_enabled' => false]);

        if ($affectedCount > 0) {
            Log::info("Отключено {$affectedCount} маршрутов LLM для недоступных моделей");
        }
    }

    /**
     * Получить список моделей из LLM Proxy
     *
     * @return array<int, array{name: string, metadata: array}>
     */
    public function fetchModels(): array
    {
        $baseUrl = rtrim((string) config('services.llm_proxy.base_url', ''), '/');
        if ($baseUrl === '') {
            Log::warning('LLM Proxy base_url не задан');
            return [];
        }

        $apiKey = (string) config('services.llm_proxy.api_key', '');
        $headers = $apiKey !== ''
            ? ['Authorization' => "Bearer {$apiKey}"]
            : [];

        try {
            $response = Http::timeout(self::TIMEOUT_SECONDS)
                ->withHeaders($headers)
                ->get("{$baseUrl}/models");
        } catch (\Exception $e) {
            Log::warning('Ошибка при запросе списка моделей LLM Proxy', [
                'error' => $e->getMessage(),
            ]);
            return [];
        }

        if (!$response->successful()) {
            Log::warning('Не удалось получить список моделей LLM Proxy', [
                'status' => $response->status(),
                'body' => $response->body(),
            ]);
            return [];
        }

        $data = $response->json();
        $items = $data['data'] ?? [];

        if (!is_array($items)) {
            return [];
        }

        return array_values(array_filter(array_map(function ($item) {
            if (!is_array($item)) {
                return null;
            }

            $name = $item['id'] ?? null;
            if (!is_string($name) || $name === '') {
                return null;
            }

            return [
                'name' => $name,
                'metadata' => $item,
            ];
        }, $items)));
    }
}
