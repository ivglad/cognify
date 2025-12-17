<?php

namespace App\Filament\Resources\Users\Schemas;

use Filament\Forms\Components\TextInput;
use Filament\Forms\Components\Select;
use Filament\Forms\Components\Toggle;
use Filament\Schemas\Schema;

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
                    ->helperText('Привязка к организации для изоляции данных'),
                Toggle::make('is_super_admin')
                    ->label('Супер-админ')
                    ->helperText('Супер-админ видит данные всех организаций')
                    ->default(false)
                    ->visible(fn () => auth()->user()?->is_super_admin ?? false)
                    ->dehydrated(fn () => auth()->user()?->is_super_admin ?? false),
                Select::make('roles')
                    ->relationship(
                        'roles',
                        'name',
                        fn ($query) => self::filterByTenant($query)
                    )
                    ->multiple()
                    ->preload()
                    ->searchable()
                    ->label('Роли'),
                Select::make('permissions')
                    ->relationship('permissions', 'name')
                    ->multiple()
                    ->preload()
                    ->searchable()
                    ->label('Разрешения'),
            ]);
    }

    private static function filterByTenant($query)
    {
        $user = auth()->user();

        if ($user?->is_super_admin) {
            return $query;
        }

        return $query->where(function ($q) use ($user) {
            $q->where('tenant_id', $user?->tenant_id)
              ->orWhereNull('tenant_id');
        });
    }
}
