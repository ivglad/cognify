<?php

namespace App\Filament\Resources\LlmRoutingProfiles\Pages;

use App\Filament\Resources\LlmRoutingProfiles\LlmRoutingProfileResource;
use App\Services\LlmProxyService;
use App\Services\LlmRoutingService;
use Filament\Actions\CreateAction;
use Filament\Resources\Pages\ListRecords;

class ListLlmRoutingProfiles extends ListRecords
{
    protected static string $resource = LlmRoutingProfileResource::class;

    public function mount(): void
    {
        app(LlmRoutingService::class)->getDefaultProfile();
        app(LlmProxyService::class)->syncModels();

        parent::mount();
    }

    protected function getHeaderActions(): array
    {
        return [
            CreateAction::make(),
        ];
    }
}
