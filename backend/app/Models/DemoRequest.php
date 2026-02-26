<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class DemoRequest extends Model
{
    use HasFactory;

    public const STATUS_PENDING = 'pending';
    public const STATUS_SENT = 'sent';
    public const STATUS_REJECTED = 'rejected';
    public const STATUS_FAILED = 'failed';

    protected $fillable = [
        'company',
        'name',
        'email_normalized',
        'phone_normalized',
        'source',
        'utm',
        'payload',
        'ip_address',
        'user_agent',
        'fingerprint_hash',
        'status',
        'reason',
        'email_error',
        'temp_password',
        'cooldown_until',
        'processed_at',
        'tenant_id',
        'user_id',
    ];

    protected $casts = [
        'utm' => 'array',
        'payload' => 'array',
        'cooldown_until' => 'datetime',
        'processed_at' => 'datetime',
        'temp_password' => 'encrypted',
    ];

    public function tenant(): BelongsTo
    {
        return $this->belongsTo(Tenant::class);
    }

    public function user(): BelongsTo
    {
        return $this->belongsTo(User::class);
    }
}
