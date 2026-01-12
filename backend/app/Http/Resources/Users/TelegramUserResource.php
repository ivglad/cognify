<?php

namespace App\Http\Resources\Users;

use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\JsonResource;

class TelegramUserResource extends JsonResource
{
    /**
     * Transform the resource into an array.
     *
     * @return array<string, mixed>
     */
    public function toArray(Request $request): array
    {
        return [
            'success' => true,
            'user' => [
                'id' => $this->id,
                'name' => $this->name,
                'telegram_id' => $this->telegram_id,
                'telegram_data' => $this->telegram_data,
                'roles' => $this->getRoleNames(),
                'is_approved' => $this->is_approved,
                'is_super_admin' => $this->is_super_admin,
                'permissions' => $this->when(
                    $this->relationLoaded('permissions'),
                    $this->getAllPermissions()->pluck('name')
                ),
            ]
        ];
    }
}