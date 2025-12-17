<?php

namespace App\Filament\Clusters\Accesses\Resources\Permissions\Schemas;

use Filament\Forms\Components\Select;
use Filament\Forms\Components\TextInput;
use Filament\Schemas\Schema;

class PermissionForm
{
    public static function configure(Schema $schema): Schema
    {
        return $schema
            ->components([
                TextInput::make('name')
                    ->label('Название')
                    ->required()
                    ->maxLength(255),

                TextInput::make('guard_name')
                    ->label('Guard')
                    ->default('web')
                    ->required(),

                Select::make('tenant_id')
                    ->label('Организация')
                    ->relationship('tenant', 'name')
                    ->searchable()
                    ->preload()
                    ->nullable()
                    ->helperText('Оставьте пустым для глобального разрешения')
                    ->visible(fn () => auth()->user()?->is_super_admin ?? false)
                    ->default(fn () => auth()->user()?->tenant_id),
            ]);
    }
}
