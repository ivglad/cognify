<?php

namespace App\Filament\Resources\ChatHistories;

use App\Filament\Resources\ChatHistories\Pages\ListChatHistories;
use App\Filament\Resources\ChatHistories\Pages\UserChatHistory;
use App\Filament\Resources\ChatHistories\Pages\ViewChatHistory;
use App\Filament\Resources\ChatHistories\Schemas\ChatHistoryForm;
use App\Filament\Resources\ChatHistories\Tables\ChatHistoriesTable;
use App\Models\ChatHistory;
use BackedEnum;
use Filament\Resources\Resource;
use Filament\Schemas\Schema;
use Filament\Support\Icons\Heroicon;
use Filament\Tables\Table;
use Illuminate\Database\Eloquent\Builder;

class ChatHistoryResource extends Resource
{
    protected static ?string $model = ChatHistory::class;

    protected static string|BackedEnum|null $navigationIcon = 'heroicon-o-chat-bubble-left-right';

    protected static ?string $navigationLabel = 'История чатов';

    protected static ?string $modelLabel = 'История чата';

    protected static ?string $pluralModelLabel = 'История чатов';

    protected static ?int $navigationSort = 2;

    /**
     * Фильтрация чатов по tenant_id для изоляции организаций
     */
    public static function getEloquentQuery(): Builder
    {
        $query = parent::getEloquentQuery();
        $user = auth()->user();

        if ($user?->is_super_admin) {
            return $query;
        }

        if ($user?->tenant_id) {
            return $query->where($query->qualifyColumn('tenant_id'), $user->tenant_id);
        }

        return $query;
    }

    public static function form(Schema $schema): Schema
    {
        return ChatHistoryForm::configure($schema);
    }

    public static function table(Table $table): Table
    {
        return ChatHistoriesTable::configure($table);
    }

    public static function getRelations(): array
    {
        return [
            //
        ];
    }

    public static function getPages(): array
    {
        return [
            'index' => ListChatHistories::route('/'),
            'user' => UserChatHistory::route('/user'),
            'view' => ViewChatHistory::route('/{record}'),
        ];
    }

    /**
     * Запрет на создание истории чатов в админке
     * История создаётся только через API при реальном общении с ботом
     */
    public static function canCreate(): bool
    {
        return false;
    }
}

