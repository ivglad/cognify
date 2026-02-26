<?php

namespace App\Http\Requests\Public;

use Illuminate\Foundation\Http\FormRequest;

class CreateDemoAccessRequest extends FormRequest
{
    public function authorize(): bool
    {
        return true;
    }

    public function rules(): array
    {
        return [
            'company' => ['nullable', 'string', 'max:255'],
            'name' => ['required', 'string', 'max:255'],
            'phone' => ['required', 'string', 'max:32'],
            'email' => ['required', 'string', 'email', 'max:255'],
            'source' => ['nullable', 'string', 'max:100'],
            'utm' => ['nullable', 'array'],
        ];
    }

    public function messages(): array
    {
        return [
            'name.required' => 'Имя обязательно для заполнения.',
            'phone.required' => 'Телефон обязателен для заполнения.',
            'email.required' => 'Email обязателен для заполнения.',
            'email.email' => 'Укажите корректный email.',
            'utm.array' => 'UTM-параметры должны быть объектом.',
        ];
    }

    protected function prepareForValidation(): void
    {
        $email = $this->input('email');
        $phone = $this->input('phone');

        $this->merge([
            'email' => is_string($email) ? mb_strtolower(trim($email)) : $email,
            'phone' => is_string($phone) ? trim($phone) : $phone,
            'company' => is_string($this->input('company')) ? trim((string) $this->input('company')) : $this->input('company'),
            'name' => is_string($this->input('name')) ? trim((string) $this->input('name')) : $this->input('name'),
            'source' => is_string($this->input('source')) ? trim((string) $this->input('source')) : $this->input('source'),
        ]);
    }
}
