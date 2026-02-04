<?php

namespace App\Filament\Resources\LlmSettings\Pages;

use App\Filament\Resources\LlmSettings\LlmSettingsResource;
use App\Services\LlmProxyService;
use App\Services\LlmSettingsService;
use Filament\Actions\CreateAction;
use App\Filament\Resources\LlmSettings\Widgets\SystemLlmSettingsWidget;
use Filament\Resources\Pages\ListRecords;

class ListLlmSettings extends ListRecords
{
    protected static string $resource = LlmSettingsResource::class;

    public function mount(): void
    {
        app(LlmSettingsService::class)->getDefaultSettings();
        app(LlmProxyService::class)->syncModels();

        parent::mount();
    }

    protected function getHeaderActions(): array
    {
        return [
            CreateAction::make(),
        ];
    }

    protected function getHeaderWidgets(): array
    {
        return [
            SystemLlmSettingsWidget::class,
        ];
    }
}
