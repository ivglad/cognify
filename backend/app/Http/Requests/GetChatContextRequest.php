<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;

class GetChatContextRequest extends FormRequest
{
    public function authorize(): bool
    {
        return true;
    }

    public function rules(): array
    {
        return [
            'telegram_id' => ['required_without:user_id', 'string'],
            'user_id' => ['required_without:telegram_id', 'integer', 'exists:users,id'],
            'messages_count' => ['sometimes', 'integer', 'min:1', 'max:50'],
        ];
    }

    public function messages(): array
    {
        return [
            'telegram_id.required_without' => 'Необходимо указать telegram_id или user_id',
            'user_id.required_without' => 'Необходимо указать user_id или telegram_id',
            'user_id.exists' => 'Пользователь не найден',
            'messages_count.integer' => 'Количество сообщений должно быть числом',
            'messages_count.min' => 'Минимальное количество сообщений: 1',
            'messages_count.max' => 'Максимальное количество сообщений: 50',
        ];
    }
}