<?php

namespace App\Filament\Resources\LlmRoutingProfiles;

use App\Filament\Resources\LlmRoutingProfiles\Pages\CreateLlmRoutingProfile;
use App\Filament\Resources\LlmRoutingProfiles\Pages\EditLlmRoutingProfile;
use App\Filament\Resources\LlmRoutingProfiles\Pages\ListLlmRoutingProfiles;
use App\Filament\Resources\LlmRoutingProfiles\Schemas\LlmRoutingProfileForm;
use App\Filament\Resources\LlmRoutingProfiles\Tables\LlmRoutingProfilesTable;
use App\Models\LlmRoutingProfile;
use BackedEnum;
use Filament\Resources\Resource;
use Filament\Schemas\Schema;
use Filament\Tables\Table;
use Illuminate\Database\Eloquent\Builder;

class LlmRoutingProfileResource extends Resource
{
    protected static ?string $model = LlmRoutingProfile::class;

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
        return LlmRoutingProfileForm::configure($schema);
    }

    public static function table(Table $table): Table
    {
        return LlmRoutingProfilesTable::configure($table);
    }

    public static function getPages(): array
    {
        return [
            'index' => ListLlmRoutingProfiles::route('/'),
            'create' => CreateLlmRoutingProfile::route('/create'),
            'edit' => EditLlmRoutingProfile::route('/{record}/edit'),
        ];
    }
}
