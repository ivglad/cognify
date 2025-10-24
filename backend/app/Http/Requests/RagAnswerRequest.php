<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;

class RagAnswerRequest extends FormRequest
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
            'query' => ['required', 'string', 'min:1'],
            'context_limit' => ['nullable', 'integer', 'min:1'],
        ];
    }

    public function messages(): array
    {
        return [
            'telegram_id.required_without' => 'Telegram ID обязателен, если не указан User ID.',
            'user_id.required_without' => 'User ID обязателен, если не указан Telegram ID.',
            'user_id.integer' => 'User ID должен быть целым числом.',
            'user_id.exists' => 'Указанный User ID не существует в системе.',
            'query.required' => 'Запрос является обязательным полем.',
            'query.string' => 'Запрос должен быть строкой.',
            'query.min' => 'Запрос не может быть пустым.',
            'context_limit.integer' => 'Лимит контекста должен быть целым числом.',
            'context_limit.min' => 'Лимит контекста должен быть не менее 1.',
        ];
    }
}