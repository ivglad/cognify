<?php

namespace App\Filament\Resources\LlmSettings\Pages;

use App\Filament\Resources\LlmSettings\LlmSettingsResource;
use App\Services\LlmProxyService;
use App\Services\LlmSettingsService;
use Filament\Resources\Pages\CreateRecord;

class CreateLlmSettings extends CreateRecord
{
    protected static string $resource = LlmSettingsResource::class;

    public function mount(): void
    {
        app(LlmSettingsService::class)->getDefaultSettings();
        app(LlmProxyService::class)->syncModels();
        
        parent::mount();
    }
}
