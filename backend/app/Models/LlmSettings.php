<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasOne;

class LlmSettings extends Model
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

    protected $table = 'llm_settings';

    protected $fillable = [
        'model_name',
        'provider_type',
        'provider',
        'base_url',
        'priority',
        'is_enabled',
        'is_system',
        'context_token_limit',
        'history_token_limit',
    ];

    protected function casts(): array
    {
        return [
            'is_enabled' => 'boolean',
            'is_system' => 'boolean',
            'priority' => 'integer',
            'context_token_limit' => 'integer',
            'history_token_limit' => 'integer',
        ];
    }

    protected static function booted(): void
    {
        static::saving(function (self $settings): void {
            if (!$settings->is_system) {
                $settings->provider_type = self::PROVIDER_TYPE_PROXY;
                $settings->provider = self::PROVIDER_PROXY;
                $settings->base_url = null;
                return;
            }

            $settings->provider_type = self::PROVIDER_TYPE_DEFAULT;
            $settings->provider = self::PROVIDER_YANDEX;
            if (empty($settings->base_url)) {
                $settings->base_url = self::YANDEX_BASE_URL;
            }
            $settings->is_enabled = true;
            if (!in_array($settings->model_name, self::YANDEX_MODELS, true)) {
                $settings->model_name = self::YANDEX_MODELS[0];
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
