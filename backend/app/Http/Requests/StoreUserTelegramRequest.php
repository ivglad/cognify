<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;

class StoreUserTelegramRequest extends FormRequest
{
    /**
     * Determine if the user is authorized to make this request.
     */
    public function authorize(): bool
    {
        return true;
    }

    /**
     * Get the validation rules that apply to the request.
     *
     * @return array<string, \Illuminate\Contracts\Validation\ValidationRule|array<mixed>|string>
     */
    public function rules(): array
    {
        return [
            'telegram_data' => ['required', 'array'],
            'telegram_data.id' => ['required', 'integer'],
            'telegram_data.is_bot' => ['sometimes', 'boolean'],
            'telegram_data.first_name' => ['sometimes', 'string', 'max:255'],
            'telegram_data.last_name' => ['sometimes', 'string', 'max:255'],
            'telegram_data.username' => ['sometimes', 'string', 'max:255'],
            'telegram_data.language_code' => ['sometimes', 'string', 'max:10'],
            'telegram_data.is_premium' => ['sometimes', 'boolean'],
            'telegram_data.added_to_attachment_menu' => ['sometimes', 'boolean'],
            'telegram_data.can_join_groups' => ['sometimes', 'boolean'],
            'telegram_data.can_read_all_group_messages' => ['sometimes', 'boolean'],
            'telegram_data.supports_inline_queries' => ['sometimes', 'boolean'],
        ];
    }
    
    /**
     * Get custom messages for validator errors.
     */
    public function messages(): array
    {
        return [
            'telegram_data.required' => 'Данные Telegram обязательны',
            'telegram_data.array' => 'Данные Telegram должны быть в формате массива',
            'telegram_data.id.required' => 'ID пользователя Telegram обязателен',
            'telegram_data.id.integer' => 'ID пользователя Telegram должен быть числом',
            'telegram_data.first_name.string' => 'Имя должно быть строкой',
            'telegram_data.first_name.max' => 'Имя не должно превышать 255 символов',
            'telegram_data.last_name.string' => 'Фамилия должна быть строкой',
            'telegram_data.last_name.max' => 'Фамилия не должна превышать 255 символов',
            'telegram_data.username.string' => 'Имя пользователя должно быть строкой',
            'telegram_data.username.max' => 'Имя пользователя не должно превышать 255 символов',
            'telegram_data.language_code.string' => 'Код языка должен быть строкой',
            'telegram_data.language_code.max' => 'Код языка не должен превышать 10 символов',
        ];
    }

    /**
     * Get the validated telegram data.
     */
    public function getTelegramData(): array
    {
        return $this->validated()['telegram_data'];
    }
}