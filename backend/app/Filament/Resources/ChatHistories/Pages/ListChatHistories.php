<?php

namespace App\Filament\Resources\ChatHistories\Pages;

use App\Filament\Resources\ChatHistories\ChatHistoryResource;
use Filament\Resources\Pages\ListRecords;

class ListChatHistories extends ListRecords
{
    protected static string $resource = ChatHistoryResource::class;

    /**
     * Кнопка создания отсутствует, так как история чатов
     * создаётся только через API при реальном общении с ботом
     */
    protected function getHeaderActions(): array
    {
        return [];
    }
}
