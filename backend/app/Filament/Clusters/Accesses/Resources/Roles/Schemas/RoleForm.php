<?php

namespace App\Filament\Clusters\Accesses\Resources\Roles\Schemas;

use Filament\Forms\Components\Select;
use Filament\Forms\Components\TextInput;
use Filament\Schemas\Schema;

class RoleForm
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
                    ->helperText('Оставьте пустым для глобальной роли')
                    ->visible(fn () => auth()->user()?->is_super_admin ?? false)
                    ->default(fn () => auth()->user()?->tenant_id),

                Select::make('permissions')
                    ->relationship(
                        'permissions',
                        'name',
                        fn ($query) => self::filterPermissionsByTenant($query)
                    )
                    ->multiple()
                    ->preload()
                    ->searchable()
                    ->label('Разрешения'),
            ]);
    }

    private static function filterPermissionsByTenant($query)
    {
        $user = auth()->user();

        // Супер-админ видит все разрешения
        if ($user?->is_super_admin) {
            return $query;
        }

        // Обычный админ видит только разрешения своего tenant'а или глобальные
        return $query->where(function ($q) use ($user) {
            $q->where($q->qualifyColumn('tenant_id'), $user?->tenant_id)
              ->orWhereNull($q->qualifyColumn('tenant_id'));
        });
    }
}
