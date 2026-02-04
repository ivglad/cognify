<?php

namespace App\Services;

use App\Models\LlmProxyModel;
use App\Models\LlmSettings;

class LlmSettingsService
{
    private const DEFAULT_YANDEX_MODEL = 'gpt-oss-120b';

    /**
     * @return array<int, string>
     */
    public function getActiveModels(): array
    {
        $settings = LlmSettings::query()
            ->where('is_enabled', true)
            ->where('provider_type', LlmSettings::PROVIDER_TYPE_PROXY)
            ->orderBy('priority')
            ->get(['model_name']);

        if ($settings->isEmpty()) {
            return [];
        }

        $modelNames = $settings->pluck('model_name')->all();
        $availableNames = LlmProxyModel::query()
            ->whereIn('name', $modelNames)
            ->where('status', 'available')
            ->pluck('name')
            ->all();

        if (empty($availableNames)) {
            $hasProxyModels = LlmProxyModel::query()->exists();
            return $hasProxyModels ? [] : $modelNames;
        }

        return array_values(array_filter(
            $modelNames,
            fn (string $name): bool => in_array($name, $availableNames, true)
        ));
    }

    public function getDefaultSettings(): ?LlmSettings
    {
        return $this->ensureDefaultSettings();
    }

    public function getDefaultModelName(): ?string
    {
        return $this->getDefaultSettings()?->model_name;
    }

    /**
     * @return array<string, mixed>
     */
    public function getDefaultModelOption(): array
    {
        $settings = $this->getDefaultSettings();
        if (!$settings) {
            return [];
        }

        return [
            'model' => $settings->model_name,
            'context_token_limit' => $settings->context_token_limit ?? 8192,
            'history_token_limit' => $settings->history_token_limit ?? 4096,
        ];
    }

    private function ensureDefaultSettings(): ?LlmSettings
    {
        $settings = LlmSettings::query()
            ->where('is_system', true)
            ->first();

        if (!$settings) {
            $settings = LlmSettings::query()
                ->whereIn('model_name', LlmSettings::YANDEX_MODELS)
                ->first();
        }

        if (!$settings) {
            $settings = LlmSettings::query()->create([
                'model_name' => self::DEFAULT_YANDEX_MODEL,
                'provider_type' => LlmSettings::PROVIDER_TYPE_DEFAULT,
                'provider' => LlmSettings::PROVIDER_YANDEX,
                'base_url' => LlmSettings::YANDEX_BASE_URL,
                'priority' => 99,
                'is_enabled' => true,
                'is_system' => true,
            ]);
            return $settings;
        }

        $settings->fill([
            'provider_type' => LlmSettings::PROVIDER_TYPE_DEFAULT,
            'provider' => LlmSettings::PROVIDER_YANDEX,
            'base_url' => LlmSettings::YANDEX_BASE_URL,
            'is_enabled' => true,
            'is_system' => true,
        ]);
        $settings->save();

        return $settings;
    }
}
