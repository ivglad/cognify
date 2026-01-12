<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;

class GetUserTelegramRequest extends FormRequest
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
            'telegram_id' => ['required', 'string', 'max:255'],
            'tenant_id' => ['nullable', 'integer', 'exists:tenants,id'],
        ];
    }

    /**
     * Get custom messages for validator errors.
     */
    public function messages(): array
    {
        return [
            'telegram_id.required' => 'ID пользователя Telegram обязателен',
            'telegram_id.string' => 'ID пользователя Telegram должен быть строкой',
            'telegram_id.max' => 'ID пользователя Telegram не должен превышать 255 символов',
        ];
    }

    /**
     * Get the validated telegram ID.
     */
    public function getTelegramId(): string
    {
        return $this->validated()['telegram_id'];
    }
}