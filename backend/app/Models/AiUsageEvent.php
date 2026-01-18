<?php

namespace App\Models;

use App\Traits\BelongsToTenant;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class AiUsageEvent extends Model
{
    use HasFactory, BelongsToTenant;

    protected $table = 'ai_usage_events';

    protected $fillable = [
        'tenant_id',
        'user_id',
        'service',
        'operation',
        'model',
        'requests_count',
        'prompt_tokens',
        'completion_tokens',
        'total_tokens',
        'audio_seconds',
        'metadata',
        'occurred_at',
    ];

    protected $casts = [
        'requests_count' => 'integer',
        'prompt_tokens' => 'integer',
        'completion_tokens' => 'integer',
        'total_tokens' => 'integer',
        'audio_seconds' => 'integer',
        'metadata' => 'array',
        'occurred_at' => 'datetime',
        'created_at' => 'datetime',
        'updated_at' => 'datetime',
    ];

    public function user(): BelongsTo
    {
        return $this->belongsTo(User::class);
    }
}
