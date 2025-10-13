<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;

class GetChatHistoryRequest extends FormRequest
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
            'limit' => ['sometimes', 'integer', 'min:1', 'max:100'],
            'offset' => ['sometimes', 'integer', 'min:0'],
        ];
    }

    public function messages(): array
    {
        return [
            'telegram_id.required_without' => 'Необходимо указать telegram_id или user_id',
            'user_id.required_without' => 'Необходимо указать user_id или telegram_id',
            'user_id.exists' => 'Пользователь не найден',
            'limit.integer' => 'Лимит должен быть числом',
            'limit.min' => 'Минимальный лимит: 1',
            'limit.max' => 'Максимальный лимит: 100',
            'offset.integer' => 'Смещение должно быть числом',
            'offset.min' => 'Смещение не может быть отрицательным',
        ];
    }
}