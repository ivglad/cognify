<?php

namespace App\Http\Requests\Audio;

use Illuminate\Foundation\Http\FormRequest;

class UploadAudioRequest extends FormRequest
{
    public function authorize(): bool
    {
        return true;
    }

    public function rules(): array
    {
        return [
            'user_id' => ['required_without:telegram_id', 'integer', 'exists:users,id'],
            'telegram_id' => ['required_without:user_id', 'string'],
            'audio' => ['required', 'file', 'mimes:webm,ogg,mp3,wav,m4a', 'max:20480'], // 20MB max
            'duration' => ['nullable', 'numeric'],
            'waveform' => ['nullable', 'string'], // Принимаем как JSON строку
        ];
    }
}

