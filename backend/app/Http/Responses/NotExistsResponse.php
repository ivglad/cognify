<?php

namespace App\Http\Responses;

use Illuminate\Http\JsonResponse;

class NotExistsResponse extends JsonResponse
{
    public function __construct(string $message = 'Такой записи или параметра не существует', int $status = 404)
    {
        parent::__construct(['message' => $message], $status);
    }
}
