<?php

namespace App\Filament\Resources\TelegramBots;

use App\Filament\Resources\TelegramBots\Pages\EditTelegramBot;
use App\Filament\Resources\TelegramBots\Pages\ListTelegramBots;
use App\Filament\Resources\TelegramBots\Schemas\TelegramBotForm;
use App\Filament\Resources\TelegramBots\Tables\TelegramBotsTable;
use App\Models\TelegramBot;
use BackedEnum;
use Filament\Resources\Resource;
use Filament\Schemas\Schema;
use Filament\Tables\Table;
use Illuminate\Database\Eloquent\Builder;

class TelegramBotResource extends Resource
{
    protected static ?string $model = TelegramBot::class;

    protected static string|BackedEnum|null $navigationIcon = 'heroicon-o-paper-airplane';

    protected static ?string $navigationLabel = 'Telegram бот';

    protected static ?string $modelLabel = 'Telegram бот';

    protected static ?string $pluralModelLabel = 'Telegram боты';

    protected static ?int $navigationSort = 2;

    public static function getEloquentQuery(): Builder
    {
        $query = parent::getEloquentQuery();
        $user = auth()->user();

        // Супер-админ видит всех ботов
        if ($user?->is_super_admin) {
            return $query;
        }

        // Обычный админ видит только бота своего tenant'а
        if ($user?->tenant_id) {
            return $query->where($query->qualifyColumn('tenant_id'), $user->tenant_id);
        }

        return $query->whereRaw('1 = 0'); // Пустой результат
    }

    public static function form(Schema $schema): Schema
    {
        return TelegramBotForm::configure($schema);
    }

    public static function table(Table $table): Table
    {
        return TelegramBotsTable::configure($table);
    }

    public static function getPages(): array
    {
        return [
            'index' => ListTelegramBots::route('/'),
            'edit' => EditTelegramBot::route('/{record}/edit'),
        ];
    }

    public static function canCreate(): bool
    {
        return false; // Боты создаются автоматически с tenant'ом
    }
}
