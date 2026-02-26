<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasMany;
use Illuminate\Database\Eloquent\Relations\HasOne;
use Illuminate\Support\Carbon;

class Tenant extends Model
{
    use HasFactory;

    protected $fillable = [
        'name',
        'slug',
        'is_active',
        'access_type',
        'access_status',
        'access_expires_at',
        'limits_json',
        'external_source',
        'external_request_id',
    ];

    protected $casts = [
        'is_active' => 'boolean',
        'access_expires_at' => 'datetime',
        'limits_json' => 'array',
    ];

    protected static function booted(): void
    {
        // Автоматически создаём запись TelegramBot при создании Tenant
        static::created(function (Tenant $tenant) {
            $tenant->telegramBot()->create();
        });
    }

    public function users(): HasMany
    {
        return $this->hasMany(User::class);
    }

    public function documents(): HasMany
    {
        return $this->hasMany(Document::class);
    }

    public function chatHistories(): HasMany
    {
        return $this->hasMany(ChatHistory::class);
    }

    public function telegramBot(): HasOne
    {
        return $this->hasOne(TelegramBot::class);
    }

    public function isDemo(): bool
    {
        return $this->access_type === 'demo';
    }

    public function isExpired(): bool
    {
        return $this->isDemo()
            && $this->access_expires_at instanceof Carbon
            && $this->access_expires_at->isPast();
    }
}
