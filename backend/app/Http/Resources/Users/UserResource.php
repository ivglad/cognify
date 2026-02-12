<?php

namespace App\Http\Resources\Users;

use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\JsonResource;

class UserResource extends JsonResource
{
    private ?string $token = null;

    public function withToken(string $token): self
    {
        $this->token = $token;

        return $this;
    }

    public function toArray(Request $request): array
    {
        return [
            'success' => true,
            'user' => [
                'id' => $this->id,
                'name' => $this->name,
                'email' => $this->email,
                'telegram_id' => $this->telegram_id,
                'telegram_data' => $this->telegram_data,
                'tenant_id' => $this->tenant_id ?? null,
                'tenant' => $this->tenant ? [
                    'id' => $this->tenant->id,
                    'name' => $this->tenant->name,
                ] : null,
                'is_super_admin' => $this->is_super_admin ?? false,
                'is_approved' => $this->is_approved ?? true,
                'roles' => $this->getRoleNames(),
                'permissions' => $this->getAllPermissions()->pluck('name'),
            ],
            'token' => $this->token ?? '',
        ];
    }
}
  