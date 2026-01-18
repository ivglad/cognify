<?php

namespace App\Services;

use App\Models\AiUsageEvent;

class AiUsageService
{
    /**
     * Регистрирует событие использования AI сервиса.
     */
    public function record(
        string $service,
        string $operation,
        ?int $tenantId,
        ?int $userId,
        int $requestsCount = 1,
        ?string $model = null,
        ?int $promptTokens = null,
        ?int $completionTokens = null,
        ?int $totalTokens = null,
        ?int $audioSeconds = null,
        array $metadata = [],
    ): void {
        $requestsCount = max(1, $requestsCount);

        $promptTokens = $this->normalizeNullableInt($promptTokens);
        $completionTokens = $this->normalizeNullableInt($completionTokens);
        $totalTokens = $this->normalizeNullableInt($totalTokens);
        $audioSeconds = $this->normalizeNullableInt($audioSeconds);

        if ($totalTokens === null && $promptTokens !== null && $completionTokens !== null) {
            $totalTokens = $promptTokens + $completionTokens;
        }

        AiUsageEvent::create([
            'tenant_id' => $tenantId,
            'user_id' => $userId,
            'service' => $service,
            'operation' => $operation,
            'model' => $model,
            'requests_count' => $requestsCount,
            'prompt_tokens' => $promptTokens,
            'completion_tokens' => $completionTokens,
            'total_tokens' => $totalTokens,
            'audio_seconds' => $audioSeconds,
            'metadata' => $metadata,
            'occurred_at' => now(),
        ]);
    }

    /**
     * Пытается извлечь usage из ответа RAG/LLM в нормализованном виде.
     */
    public function recordFromUsageArray(
        string $service,
        string $operation,
        ?int $tenantId,
        ?int $userId,
        array $usage,
        array $metadata = [],
    ): void {
        $promptTokens = $this->normalizeNullableInt($usage['prompt_tokens'] ?? $usage['promptTokens'] ?? null);
        $completionTokens = $this->normalizeNullableInt($usage['completion_tokens'] ?? $usage['completionTokens'] ?? null);
        $totalTokens = $this->normalizeNullableInt($usage['total_tokens'] ?? $usage['totalTokens'] ?? null);
        $model = isset($usage['model']) && is_string($usage['model']) ? $usage['model'] : null;

        $this->record(
            service: $service,
            operation: $operation,
            tenantId: $tenantId,
            userId: $userId,
            requestsCount: 1,
            model: $model,
            promptTokens: $promptTokens,
            completionTokens: $completionTokens,
            totalTokens: $totalTokens,
            audioSeconds: null,
            metadata: $metadata,
        );
    }

    private function normalizeNullableInt(mixed $value): ?int
    {
        if ($value === null) {
            return null;
        }

        if (is_numeric($value)) {
            $intValue = (int) $value;
            return $intValue >= 0 ? $intValue : null;
        }

        return null;
    }
}

