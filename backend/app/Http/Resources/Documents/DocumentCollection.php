<?php

namespace App\Http\Resources\Documents;

use Illuminate\Http\Resources\Json\ResourceCollection;

class DocumentCollection extends ResourceCollection
{
    public function toArray($request)
    {
        return [
            'success' => true,
            'data' => DocumentResource::collection($this->collection)
        ];
    }
}