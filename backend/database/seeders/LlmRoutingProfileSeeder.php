<?php

namespace Database\Seeders;

use App\Models\LlmRoutingProfile;
use Illuminate\Database\Seeder;

/**
 * Seeder для создания системного профиля LLM (Yandex).
 * 
 * Создаёт дефолтный профиль Yandex с приоритетом 99 (последний в очереди).
 * Это гарантирует, что proxy модели будут использоваться первыми.
 */
class LlmRoutingProfileSeeder extends Seeder
{
    public function run(): void
    {
        LlmRoutingProfile::query()->updateOrCreate(
            ['is_system' => true],
            [
                'model_name' => LlmRoutingProfile::YANDEX_MODELS[0],
                'provider_type' => LlmRoutingProfile::PROVIDER_TYPE_DEFAULT,
                'provider' => LlmRoutingProfile::PROVIDER_YANDEX,
                'base_url' => LlmRoutingProfile::YANDEX_BASE_URL,
                'priority' => 99,
                'is_enabled' => true,
                'is_system' => true,
            ]
        );
    }
}
