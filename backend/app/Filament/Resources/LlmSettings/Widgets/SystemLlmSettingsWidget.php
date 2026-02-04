<?php

namespace App\Filament\Resources\LlmSettings\Widgets;

use App\Models\LlmSettings;
use Filament\Forms\Components\TextInput;
use Filament\Forms\Concerns\InteractsWithForms;
use Filament\Forms\Contracts\HasForms;
use Filament\Schemas\Schema;

use Filament\Notifications\Notification;
use Filament\Widgets\Widget;

class SystemLlmSettingsWidget extends Widget implements HasForms
{
    use InteractsWithForms;

    protected string $view = 'filament.resources.llm-settings.widgets.system-llm-settings-widget';

    protected int | string | array $columnSpan = 'full';

    public ?array $data = [];

    public function mount(): void
    {
        $settings = LlmSettings::where('is_system', true)->first();
        if ($settings) {
            $this->form->fill([
                'context_token_limit' => $settings->context_token_limit,
                'history_token_limit' => $settings->history_token_limit,
            ]);
        }
    }

    public function form(Schema $schema): Schema
    {
        return $schema
            ->components([
                TextInput::make('context_token_limit')
                    ->label('Лимит токенов контекста')
                    ->numeric()
                    ->minValue(256)
                    ->maxValue(65536)
                    ->required()
                    ->helperText('Максимум токенов для контекста (чанки документов)'),
                TextInput::make('history_token_limit')
                    ->label('Лимит токенов истории')
                    ->numeric()
                    ->minValue(0)
                    ->maxValue(65536)
                    ->required()
                    ->helperText('Максимум токенов для истории чата'),
            ])
            ->statePath('data')
            ->columns(2);
    }

    public function save(): void
    {
        $data = $this->form->getState();

        $settings = LlmSettings::where('is_system', true)->first();
        if ($settings) {
            $settings->update($data);
            
            Notification::make() 
                ->title('Настройки сохранены')
                ->success()
                ->send();
        }
    }
}
