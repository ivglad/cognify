<?php

namespace App\Http\Responses;

use Illuminate\Http\JsonResponse;

class UnauthorizedResponse extends JsonResponse
{
    public function __construct(string $message = 'Неверный email или пароль')
    {
        parent::__construct(['success' => false, 'message' => $message], 401);
    }
}
