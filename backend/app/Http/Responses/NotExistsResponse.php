<?php

namespace App\Http\Responses;

use Illuminate\Http\JsonResponse;

class NotExistsResponse extends JsonResponse
{
    public function __construct(string $message = 'Такой записи или параметра не существует')
    {
        parent::__construct(['message' => $message], 404);
    }
}
