<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Support\Str;

class TelegramBot extends Model
{
    use HasFactory;

    protected static function booted(): void
    {
        static::saving(function (TelegramBot $bot) {
            if ($bot->is_active) {
                $bot->last_error_at = null;
                $bot->last_error_message = null;
            }
        });
    }

    protected $fillable = [
        'tenant_id',
        'bot_token',
        'bot_username',
        'webhook_secret',
        'is_active',
        'last_error_at',
        'last_error_message',
    ];

    protected $casts = [
        'is_active' => 'boolean',
        'last_error_at' => 'datetime',
    ];

    protected $hidden = [
        'bot_token',
        'webhook_secret',
    ];

    public function tenant(): BelongsTo
    {
        return $this->belongsTo(Tenant::class);
    }

    /**
     * Проверяет, настроен ли бот (есть токен)
     */
    public function isConfigured(): bool
    {
        return !empty($this->bot_token);
    }

    /**
     * Генерирует webhook secret если его нет
     */
    public function ensureWebhookSecret(): string
    {
        if (!$this->webhook_secret) {
            $this->webhook_secret = Str::random(64);
            $this->save();
        }

        return $this->webhook_secret;
    }

    /**
     * Активирует бота
     */
    public function activate(): void
    {
        $this->update([
            'is_active' => true,
            'last_error_at' => null,
            'last_error_message' => null,
        ]);
    }

    /**
     * Деактивирует бота с ошибкой
     */
    public function deactivateWithError(string $message): void
    {
        $this->update([
            'is_active' => false,
            'last_error_at' => now(),
            'last_error_message' => $message,
        ]);
    }

    /**
     * Сбрасывает настройки бота до начального состояния
     */
    public function reset(): void
    {
        $this->update([
            'bot_token' => null,
            'bot_username' => null,
            'webhook_secret' => null,
            'is_active' => false,
            'last_error_at' => null,
            'last_error_message' => null,
        ]);
    }
}
