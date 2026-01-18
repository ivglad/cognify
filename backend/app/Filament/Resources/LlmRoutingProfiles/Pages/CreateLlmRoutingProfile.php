<?php

namespace App\Filament\Resources\LlmRoutingProfiles\Pages;

use App\Filament\Resources\LlmRoutingProfiles\LlmRoutingProfileResource;
use App\Services\LlmProxyService;
use App\Services\LlmRoutingService;
use Filament\Resources\Pages\CreateRecord;

class CreateLlmRoutingProfile extends CreateRecord
{
    protected static string $resource = LlmRoutingProfileResource::class;

    public function mount(): void
    {
        app(LlmRoutingService::class)->getDefaultProfile();
        // Синхронизируем модели при открытии формы создания
        app(LlmProxyService::class)->syncModels();
        
        parent::mount();
    }
}
