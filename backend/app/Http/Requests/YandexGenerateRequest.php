<?php

namespace App\Http\Requests;

use Illuminate\Foundation\Http\FormRequest;

class YandexGenerateRequest extends FormRequest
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
     */
    public function rules(): array
    {
        return [
            'message' => ['required', 'string', 'max:4000'],
            'context' => ['nullable', 'string', 'max:8000'],
        ];
    }

    /**
     * Get custom messages for validator errors.
     */
    public function messages(): array
    {
        return [
            'message.required' => 'Сообщение обязательно для заполнения',
            'message.string' => 'Сообщение должно быть строкой',
            'message.max' => 'Сообщение не может превышать 4000 символов',
            'context.string' => 'Контекст должен быть строкой',
            'context.max' => 'Контекст не может превышать 8000 символов',
        ];
    }
}