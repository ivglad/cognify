<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasOne;

class LlmRoutingProfile extends Model
{
    public const PROVIDER_TYPE_DEFAULT = 'default';
    public const PROVIDER_TYPE_PROXY = 'proxy';

    public const PROVIDER_YANDEX = 'yandex';
    public const PROVIDER_PROXY = 'proxy';

    public const YANDEX_BASE_URL = 'https://llm.api.cloud.yandex.net/v1';

    public const YANDEX_MODELS = [
        'gpt-oss-120b',
        'yandexgpt',
    ];

    protected $table = 'llm_routing_profiles';

    protected $fillable = [
        'model_name',
        'provider_type',
        'provider',
        'base_url',
        'priority',
        'is_enabled',
        'is_system',
    ];

    protected function casts(): array
    {
        return [
            'is_enabled' => 'boolean',
            'is_system' => 'boolean',
            'priority' => 'integer',
        ];
    }

    protected static function booted(): void
    {
        static::saving(function (self $profile): void {
            if (!$profile->is_system) {
                $profile->provider_type = self::PROVIDER_TYPE_PROXY;
                $profile->provider = self::PROVIDER_PROXY;
                $profile->base_url = null;
                return;
            }

            $profile->provider_type = self::PROVIDER_TYPE_DEFAULT;
            $profile->provider = self::PROVIDER_YANDEX;
            // Устанавливаем дефолтный base_url только если он пустой
            if (empty($profile->base_url)) {
                $profile->base_url = self::YANDEX_BASE_URL;
            }
            $profile->is_enabled = true;
            if (!in_array($profile->model_name, self::YANDEX_MODELS, true)) {
                $profile->model_name = self::YANDEX_MODELS[0];
            }
        });
    }

    public function isSystem(): bool
    {
        return (bool) $this->is_system;
    }

    public function proxyModel(): HasOne
    {
        return $this->hasOne(LlmProxyModel::class, 'name', 'model_name');
    }
}
