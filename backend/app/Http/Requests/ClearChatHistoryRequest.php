<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;

class ClearChatHistoryRequest extends FormRequest
{
    public function rules(): array
    {
        return [
            'telegram_id' => ['required_without:user_id', 'string'],
            'user_id' => ['required_without:telegram_id', 'integer', 'exists:users,id'],
        ];
    }

    public function messages(): array
    {
        return [
            'telegram_id.required_without' => 'Необходимо указать telegram_id или user_id',
            'user_id.required_without' => 'Необходимо указать user_id или telegram_id',
            'user_id.exists' => 'Пользователь не найден',
        ];
    }
}