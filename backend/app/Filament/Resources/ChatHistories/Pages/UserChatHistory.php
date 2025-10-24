<?php

namespace App\Filament\Resources\ChatHistories\Pages;

use App\Filament\Resources\ChatHistories\ChatHistoryResource;
use App\Models\User;
use Filament\Resources\Pages\ListRecords;
use Filament\Actions\Action;
use Illuminate\Database\Eloquent\Builder;

class UserChatHistory extends ListRecords
{
    protected static string $resource = ChatHistoryResource::class;

    public function getTitle(): string
    {
        $userId = request()->query('user');
        
        if ($userId) {
            $user = User::find($userId);
            return $user ? "История чата: {$user->name}" : 'История чата';
        }

        return 'История чатов';
    }

    protected function getHeaderActions(): array
    {
        return [
            Action::make('back')
                ->label('Назад к пользователям')
                ->url(route('filament.admin.resources.users.index'))
                ->icon('heroicon-o-arrow-left')
                ->color('gray'),
        ];
    }

    protected function getTableQuery(): ?Builder
    {
        $query = static::$resource::getEloquentQuery();
        
        $userId = request()->query('user');
        
        if ($userId) {
            $query->where('user_id', $userId);
        }

        return $query;
    }
}
