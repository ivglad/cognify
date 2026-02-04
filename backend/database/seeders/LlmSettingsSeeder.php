<?php

namespace Database\Seeders;

use App\Models\LlmSettings;
use Illuminate\Database\Seeder;

class LlmSettingsSeeder extends Seeder
{
    public function run(): void
    {
        LlmSettings::query()->updateOrCreate(
            ['is_system' => true],
            [
                'model_name' => LlmSettings::YANDEX_MODELS[0],
                'provider_type' => LlmSettings::PROVIDER_TYPE_DEFAULT,
                'provider' => LlmSettings::PROVIDER_YANDEX,
                'base_url' => LlmSettings::YANDEX_BASE_URL,
                'priority' => 99,
                'is_enabled' => true,
                'is_system' => true,
            ]
        );
    }
}
