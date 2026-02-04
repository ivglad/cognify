<?php

namespace App\Filament\Resources\LlmSettings;

use App\Filament\Resources\LlmSettings\Pages\CreateLlmSettings;
use App\Filament\Resources\LlmSettings\Pages\EditLlmSettings;
use App\Filament\Resources\LlmSettings\Pages\ListLlmSettings;
use App\Filament\Resources\LlmSettings\Schemas\LlmSettingsForm;
use App\Filament\Resources\LlmSettings\Tables\LlmSettingsTable;
use App\Models\LlmSettings;
use BackedEnum;
use Filament\Resources\Resource;
use Filament\Schemas\Schema;
use Filament\Tables\Table;
use Illuminate\Database\Eloquent\Builder;

class LlmSettingsResource extends Resource
{
    protected static ?string $model = LlmSettings::class;

    protected static string|BackedEnum|null $navigationIcon = 'heroicon-o-cpu-chip';

    protected static ?string $navigationLabel = 'LLM настройки';

    protected static ?string $modelLabel = 'LLM настройка';

    protected static ?string $pluralModelLabel = 'LLM настройки';

    protected static ?int $navigationSort = 3;

    public static function canViewAny(): bool
    {
        return auth()->user()?->is_super_admin ?? false;
    }

    public static function getEloquentQuery(): Builder
    {
        return parent::getEloquentQuery()->with('proxyModel');
    }

    public static function form(Schema $schema): Schema
    {
        return LlmSettingsForm::configure($schema);
    }

    public static function table(Table $table): Table
    {
        return LlmSettingsTable::configure($table);
    }

    public static function getPages(): array
    {
        return [
            'index' => ListLlmSettings::route('/'),
            'create' => CreateLlmSettings::route('/create'),
            'edit' => EditLlmSettings::route('/{record}/edit'),
        ];
    }
}
