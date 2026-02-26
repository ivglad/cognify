<?php

namespace App\Http\Requests\Audio;

use Illuminate\Foundation\Http\FormRequest;

class StoreAudioRequest extends FormRequest
{
    public function authorize(): bool
    {
        return true;
    }

    public function rules(): array
    {
        return [
            'telegram_id' => ['required', 'string'],
            'audio_path' => ['required', 'string'],
            'tenant_id' => ['sometimes', 'integer', 'exists:tenants,id'],
            'duration' => ['nullable', 'integer'],
            'file_size' => ['nullable', 'integer'],
            'mime_type' => ['nullable', 'string'],
            'transcription' => ['nullable', 'string'],
        ];
    }
}
