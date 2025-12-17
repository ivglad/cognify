<?php

namespace App\Filament\Resources\TelegramBots\Pages;

use App\Filament\Resources\TelegramBots\TelegramBotResource;
use Filament\Resources\Pages\EditRecord;

class EditTelegramBot extends EditRecord
{
    protected static string $resource = TelegramBotResource::class;

    protected function afterSave(): void
    {
        // Если токен изменился, генерируем новый webhook secret
        if ($this->record->wasChanged('bot_token') && $this->record->bot_token) {
            $this->record->ensureWebhookSecret();
        }
    }
}
