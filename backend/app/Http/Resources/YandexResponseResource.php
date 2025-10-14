<?php

namespace App\Http\Resources;

use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\JsonResource;

class YandexResponseResource extends JsonResource
{
    /**
     * Transform the resource into an array.
     */
    public function toArray(Request $request): array
    {
        return [
            'response' => $this->resource['response'],
            'message' => $this->resource['message'],
            'context' => $this->resource['context'],
            'generated_at' => now()->toISOString(),
        ];
    }
}