<?php

namespace App\Services;

use App\Models\LlmProxyModel;
use App\Models\LlmRoutingProfile;

class LlmRoutingService
{
    private const DEFAULT_YANDEX_MODEL = 'gpt-oss-120b';

    /**
     * @return array<int, string>
     */
    public function getActiveModels(): array
    {
        $profiles = LlmRoutingProfile::query()
            ->where('is_enabled', true)
            ->where('provider_type', LlmRoutingProfile::PROVIDER_TYPE_PROXY)
            ->orderBy('priority')
            ->get(['model_name']);

        if ($profiles->isEmpty()) {
            return [];
        }

        $modelNames = $profiles->pluck('model_name')->all();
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

    public function getDefaultProfile(): ?LlmRoutingProfile
    {
        return $this->ensureDefaultProfile();
    }

    public function getDefaultModelName(): ?string
    {
        return $this->getDefaultProfile()?->model_name;
    }

    /**
     * @return array<string, string>
     */
    public function getDefaultModelOption(): array
    {
        $model = $this->getDefaultModelName();
        return $model ? ['model' => $model] : [];
    }

    private function ensureDefaultProfile(): ?LlmRoutingProfile
    {
        $profile = LlmRoutingProfile::query()
            ->where('is_system', true)
            ->first();

        if (!$profile) {
            $profile = LlmRoutingProfile::query()
                ->whereIn('model_name', LlmRoutingProfile::YANDEX_MODELS)
                ->first();
        }

        if (!$profile) {
            $profile = LlmRoutingProfile::query()->create([
                'model_name' => self::DEFAULT_YANDEX_MODEL,
                'provider_type' => LlmRoutingProfile::PROVIDER_TYPE_DEFAULT,
                'provider' => LlmRoutingProfile::PROVIDER_YANDEX,
                'base_url' => LlmRoutingProfile::YANDEX_BASE_URL,
                'priority' => 99,
                'is_enabled' => true,
                'is_system' => true,
            ]);
            return $profile;
        }

        $profile->fill([
            'provider_type' => LlmRoutingProfile::PROVIDER_TYPE_DEFAULT,
            'provider' => LlmRoutingProfile::PROVIDER_YANDEX,
            'base_url' => LlmRoutingProfile::YANDEX_BASE_URL,
            'is_enabled' => true,
            'is_system' => true,
        ]);
        $profile->save();

        return $profile;
    }
}
