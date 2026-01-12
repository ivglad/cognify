<?php

namespace App\Filament\Resources\Users\Schemas;

use Filament\Forms\Components\TextInput;
use Filament\Forms\Components\Select;
use Filament\Forms\Components\Toggle;
use Filament\Schemas\Schema;


use Illuminate\Database\Eloquent\Builder;

class UserForm
{
    public static function configure(Schema $schema): Schema
    {
        return $schema
            ->components([
                TextInput::make('name')
                    ->label('Имя')
                    ->required(),
                TextInput::make('email')
                    ->label('Email')
                    ->email()
                    ->required()
                    ->unique(ignoreRecord: true),
                TextInput::make('password')
                    ->label('Пароль')
                    ->password()
                    ->revealable()
                    ->dehydrated(fn ($state) => filled($state))
                    ->required(fn (string $operation): bool => $operation === 'create')
                    ->minLength(8)
                    ->helperText('Минимум 8 символов. Оставьте пустым при редактировании, чтобы не менять.'),
                Select::make('tenant_id')
                    ->label('Организация')
                    ->relationship('tenant', 'name')
                    ->searchable()
                    ->preload()
                    ->nullable()
                    ->helperText('Привязка к организации для изоляции данных')
                    // Только супер-админ может видеть и выбирать организацию
                    ->visible(fn () => auth()->user()?->is_super_admin ?? false)
                    // Для обычных админов устанавливаем их tenant_id по умолчанию
                    ->default(fn () => auth()->user()?->tenant_id)
                    ->live(),
                Toggle::make('is_super_admin')
                    ->label('Супер-админ')
                    ->helperText('Супер-админ видит данные всех организаций')
                    ->default(false)
                    ->visible(fn () => auth()->user()?->is_super_admin ?? false)
                    ->dehydrated(fn () => auth()->user()?->is_super_admin ?? false),
                Toggle::make('is_approved')
                    ->label('Одобрен')
                    ->helperText('Пользователь может взаимодействовать с системой')
                    ->default(false)
                    ->disabled(fn ($record) => $record?->is_super_admin || $record?->hasRole(['admin', 'админ']))
                    ->visible(fn () => auth()->user()->is_super_admin || auth()->user()->hasRole(['admin', 'админ'])),
                Select::make('roles')
                    ->relationship(
                        'roles',
                        'name',
                        fn (Builder $query, $get) => self::filterByTenant($query, $get)
                    )
                    ->multiple()
                    ->preload()
                    ->searchable()
                    ->label('Роли'),
                Select::make('permissions')
                    ->relationship(
                        'permissions',
                        'name',
                        fn (Builder $query, $get) => self::filterByTenant($query, $get)
                    )
                    ->multiple()
                    ->preload()
                    ->searchable()
                    ->label('Разрешения'),
            ]);
    }

    private static function filterByTenant(Builder $query, $get)
    {
        $user = auth()->user();
        $selectedTenantId = $get('tenant_id');

        // Если это супер-админ, он может видеть роли выбранного тенанта + глобальные
        if ($user?->is_super_admin) {
            if ($selectedTenantId) {
                return $query->where(function ($q) use ($selectedTenantId) {
                    $q->where($q->qualifyColumn('tenant_id'), $selectedTenantId)
                      ->orWhereNull($q->qualifyColumn('tenant_id'));
                });
            }
            // Если тенант не выбран, показываем только глобальные роли
            return $query->whereNull($query->qualifyColumn('tenant_id'));
        }

        // Обычный админ видит только роли своего tenant'а или глобальные
        return $query->where(function ($q) use ($user) {
            $q->where($q->qualifyColumn('tenant_id'), $user?->tenant_id)
              ->orWhereNull($q->qualifyColumn('tenant_id'));
        });
    }
}
