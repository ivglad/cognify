<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;

class SendMessageRequest extends FormRequest
{
    public function authorize(): bool
    {
        return true;
    }

    public function rules(): array
    {
        $rules = [
            'message' => ['required', 'string', 'max:4000'],
            'message_type' => ['sometimes', 'string', 'in:text,document,photo,voice'],
            'document_ids' => ['sometimes', 'array'],
            'document_ids.*' => ['integer'],
            'tenant_id' => ['sometimes', 'integer', 'exists:tenants,id'],
            'metadata' => ['sometimes', 'array'],
            'metadata.file_name' => ['sometimes', 'string', 'max:255'],
            'metadata.file_size' => ['sometimes', 'integer', 'min:0'],
            'metadata.mime_type' => ['sometimes', 'string', 'max:100'],
        ];

        // Проверяем авторизацию через Sanctum (Bearer-токен) или стандартную сессию
        $isAuthenticated = auth('sanctum')->check() || auth()->check();
        
        if (!$isAuthenticated) {
            // Для неавторизованных запросов (Telegram-бот) требуем идентификатор
            $rules['telegram_id'] = ['required_without:user_id', 'string'];
            $rules['user_id'] = ['required_without:telegram_id', 'integer', 'exists:users,id'];
        } else {
            // Для авторизованных (фронтенд) — опционально
            $rules['telegram_id'] = ['nullable', 'string'];
            $rules['user_id'] = ['nullable', 'integer', 'exists:users,id'];
        }

        return $rules;
    }

    public function messages(): array
    {
        return [
            'telegram_id.required_without' => 'Необходимо указать telegram_id или user_id',
            'user_id.required_without' => 'Необходимо указать user_id или telegram_id',
            'user_id.exists' => 'Пользователь не найден',
            'message.required' => 'Сообщение не может быть пустым',
            'message.max' => 'Сообщение слишком длинное (максимум 4000 символов)',
            'message_type.in' => 'Неподдерживаемый тип сообщения',
        ];
    }
}