<?php

namespace App\Http\Resources\Documents;

use Illuminate\Http\Resources\Json\JsonResource;

class DocumentResource extends JsonResource
{
    public function toArray($request)
    {
        return [
            'id' => $this->id,
            'name' => $this->name,
            'processing_status' => $this->processing_status,
            'created_at' => $this->created_at,
            'updated_at' => $this->updated_at,
            'owner' => $this->user,
            'is_owner' => $this->user_id === $request->user()?->id,
            'roles' => $this->roles->pluck('name'),
            'permissions' => $this->permissions->pluck('name'),
        ];
    }
}