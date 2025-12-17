<?php

namespace App\Filament\Resources\Users\Schemas;

use Filament\Forms\Components\TextInput;
use Filament\Forms\Components\Select;
use Filament\Forms\Components\Toggle;
use Filament\Forms\Components\Section;
use Filament\Forms\Components\Actions\Action;
use Filament\Forms\Set;
use Filament\Schemas\Schema;
use Illuminate\Support\Str;

class UserForm
{
    public static function configure(Schema $schema): Schema
    {
        return $schema
            ->components([
                Section::make('Основная информация')
                    ->schema([
                        TextInput::make('name')
                            ->label('Имя')
                            ->required(),
                        TextInput::make('email')
                            ->label('Email')
                            ->email()
                            ->required()
                            ->unique(ignoreRecord: true),
                    ])->columns(2),

                Section::make('Пароль')
                    ->schema([
                        TextInput::make('password')
                            ->label('Пароль')
                            ->password()
                            ->revealable()
                            ->dehydrated(fn ($state) => filled($state))
                            ->required(fn (string $operation): bool => $operation === 'create')
                            ->minLength(8)
                            ->suffixAction(
                                Action::make('generate')
                                    ->icon('heroicon-o-sparkles')
                                    ->action(function (Set $set) {
                                        $set('password', Str::password(12));
                                    })
                            )
                            ->helperText('Минимум 8 символов. Нажмите ✨ для генерации.'),
                    ]),

                Section::make('Организация и доступ')
                    ->schema([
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
                            ->default(false),
                    ])->columns(2),

                Section::make('Роли и разрешения')
                    ->schema([
                        Select::make('roles')
                            ->relationship('roles', 'name')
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
                    ])->columns(2),
            ]);
    }
}
