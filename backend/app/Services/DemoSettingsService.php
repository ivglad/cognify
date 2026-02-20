<?php

namespace App\Services;

use App\Models\DemoSettings;

class DemoSettingsService
{
    private const DEFAULT_LIMITS = [
        'max_users' => 1,
        'max_documents' => 3,
        'max_storage_mb' => 100,
        'max_document_size_mb' => 30,
        'max_requests_per_day' => 20,
        'max_tokens_per_day' => 250000,
        'max_stt_seconds_per_day' => 1800,
    ];

    private const LEGACY_KEY_MAP = [
        'max_rag_requests_per_day' => 'max_requests_per_day',
        'max_rag_tokens_per_day' => 'max_tokens_per_day',
    ];

    private ?DemoSettings $cached = null;

    /**
     * Возвращает единственную запись настроек, создавая её при первом обращении.
     */
    public function getSettings(): DemoSettings
    {
        if ($this->cached !== null) {
            return $this->cached;
        }

        $settings = DemoSettings::query()->first();

        if (!$settings) {
            $settings = $this->createDefaults();
        }

        $this->cached = $settings;

        return $settings;
    }

    public function isEnabled(): bool
    {
        return (bool) $this->getSettings()->is_enabled;
    }

    public function getApiKey(): ?string
    {
        return $this->getSettings()->api_key;
    }

    public function getDays(): int
    {
        return max(1, (int) $this->getSettings()->days);
    }

    public function getCooldownHours(): int
    {
        return max(0, (int) $this->getSettings()->cooldown_hours);
    }

    public function getThrottlePerHour(): int
    {
        return max(0, (int) $this->getSettings()->throttle_per_hour);
    }

    public function getThrottlePerDay(): int
    {
        return max(0, (int) $this->getSettings()->throttle_per_day);
    }

    public function getManagerEmails(): array
    {
        return is_array($this->getSettings()->manager_emails)
            ? array_values(array_filter($this->getSettings()->manager_emails))
            : [];
    }

    public function getDefaultDemoLimits(): array
    {
        $stored = $this->getSettings()->limits;
        $defaults = self::DEFAULT_LIMITS;

        if (!is_array($stored)) {
            return $defaults;
        }

        // Перенос устаревших ключей в новые имена для старых записей БД
        foreach (self::LEGACY_KEY_MAP as $old => $new) {
            if (!isset($stored[$new]) && isset($stored[$old])) {
                $stored[$new] = $stored[$old];
            }
            unset($stored[$old]);
        }

        $merged = array_merge($defaults, $stored);

        foreach ($defaults as $key => $value) {
            $merged[$key] = max(0, (int) ($merged[$key] ?? $value));
        }

        return $merged;
    }

    /**
     * Обновляет настройки и сбрасывает кэш.
     */
    public function update(array $data): DemoSettings
    {
        $settings = $this->getSettings();
        $settings->update($data);

        $this->cached = null;

        return $settings->fresh();
    }

    /**
     * Возвращает настройки в формате для API-ответа (API-ключ маскируется).
     */
    public function toApiArray(): array
    {
        $settings = $this->getSettings();

        return [
            'is_enabled' => $settings->is_enabled,
            'api_key_set' => !empty($settings->api_key),
            'api_key_hint' => $this->maskApiKey($settings->api_key),
            'days' => $settings->days,
            'cooldown_hours' => $settings->cooldown_hours,
            'throttle_per_hour' => $settings->throttle_per_hour,
            'throttle_per_day' => $settings->throttle_per_day,
            'limits' => $this->getDefaultDemoLimits(),
            'manager_emails' => $this->getManagerEmails(),
        ];
    }

    private function maskApiKey(?string $key): ?string
    {
        if (empty($key)) {
            return null;
        }

        $len = mb_strlen($key);
        if ($len <= 6) {
            return str_repeat('*', $len);
        }

        return mb_substr($key, 0, 4) . str_repeat('*', $len - 6) . mb_substr($key, -2);
    }

    private function createDefaults(): DemoSettings
    {
        return DemoSettings::create([
            'is_enabled' => (bool) config('demo.enabled', true),
            'api_key' => config('demo.api_key') ?: null,
            'days' => max(1, (int) config('demo.days', 3)),
            'cooldown_hours' => max(0, (int) config('demo.cooldown_hours', 72)),
            'throttle_per_hour' => max(0, (int) config('demo.throttle_per_hour', 10)),
            'throttle_per_day' => max(0, (int) config('demo.throttle_per_day', 30)),
            'limits' => self::DEFAULT_LIMITS,
            'manager_emails' => [],
        ]);
    }
}
