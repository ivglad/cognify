<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class LlmProxyModel extends Model
{
    protected $table = 'llm_proxy_models';

    protected $fillable = [
        'name',
        'status',
        'metadata',
        'last_seen_at',
    ];

    protected function casts(): array
    {
        return [
            'metadata' => 'array',
            'last_seen_at' => 'datetime',
        ];
    }

    /**
     * Проверить доступна ли модель
     */
    public function isAvailable(): bool
    {
        return $this->status === 'available';
    }

    /**
     * Получить провайдера модели из метаданных
     */
    public function getProviderAttribute(): ?string
    {
        return data_get($this->metadata, 'owned_by');
    }
}
