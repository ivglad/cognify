<?php

namespace App\Filament\Clusters\Accesses\Resources\Roles\Schemas;

use Filament\Forms\Components\Select;
use Filament\Forms\Components\TextInput;
use Filament\Schemas\Schema;
use Illuminate\Database\Eloquent\Builder;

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
                    ->default(fn () => auth()->user()?->tenant_id)
                    ->live(),

                Select::make('permissions')
                    ->relationship(
                        'permissions',
                        'name',
                        fn (Builder $query, $get) => self::filterPermissionsByTenant($query, $get)
                    )
                    ->multiple()
                    ->preload()
                    ->searchable()
                    ->label('Разрешения'),
            ]);
    }

    /**
     * Фильтрует разрешения по tenant_id
     */
    private static function filterPermissionsByTenant(Builder $query, $get): Builder
    {
        $user = auth()->user();
        $selectedTenantId = $get('tenant_id');

        // Супер-админ: фильтруем по выбранному tenant
        if ($user?->is_super_admin) {
            if ($selectedTenantId) {
                return $query->where(function ($q) use ($selectedTenantId) {
                    $q->where($q->qualifyColumn('tenant_id'), $selectedTenantId)
                      ->orWhereNull($q->qualifyColumn('tenant_id'));
                });
            }
            return $query->whereNull($query->qualifyColumn('tenant_id'));
        }

        // Обычный админ: только его tenant или глобальные
        return $query->where(function ($q) use ($user) {
            $q->where($q->qualifyColumn('tenant_id'), $user?->tenant_id)
              ->orWhereNull($q->qualifyColumn('tenant_id'));
        });
    }
}
