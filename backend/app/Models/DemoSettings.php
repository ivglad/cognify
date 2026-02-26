<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class DemoSettings extends Model
{
    protected $table = 'demo_settings';

    protected $fillable = [
        'is_enabled',
        'api_key',
        'days',
        'cooldown_hours',
        'throttle_per_hour',
        'throttle_per_day',
        'limits',
        'manager_emails',
    ];

    protected function casts(): array
    {
        return [
            'is_enabled' => 'boolean',
            'days' => 'integer',
            'cooldown_hours' => 'integer',
            'throttle_per_hour' => 'integer',
            'throttle_per_day' => 'integer',
            'limits' => 'array',
            'manager_emails' => 'array',
        ];
    }
}
