<?php

namespace App\Filament\Widgets;

use App\Models\ChatHistory;
use App\Models\Document;
use App\Models\User;
use Filament\Widgets\StatsOverviewWidget;
use Filament\Widgets\StatsOverviewWidget\Stat;

class StatsOverview extends StatsOverviewWidget
{
    protected static ?int $sort = 0;

    protected function getStats(): array
    {
        $user = auth()->user();

        // Для супер-админа показываем общую статистику
        // Для обычного админа — только его tenant (Global Scope работает автоматически)

        $usersCount = $this->getUsersCount($user);
        $documentsCount = Document::count();
        $messagesCount = ChatHistory::count();
        $todayMessages = ChatHistory::whereDate('created_at', today())->count();

        $stats = [
            Stat::make('Сообщений сегодня', $todayMessages)
                ->description('За текущий день')
                ->descriptionIcon('heroicon-m-chat-bubble-left-right')
                ->color('success'),

            Stat::make('Всего сообщений', $messagesCount)
                ->description('В системе')
                ->descriptionIcon('heroicon-m-chat-bubble-left-right')
                ->color('info'),

            Stat::make('Документов', $documentsCount)
                ->description('Загружено')
                ->descriptionIcon('heroicon-m-document-text')
                ->color('warning'),
        ];

        // Показываем количество пользователей
        if ($user?->is_super_admin) {
            $stats[] = Stat::make('Пользователей', $usersCount)
                ->description('Всего в системе')
                ->descriptionIcon('heroicon-m-users')
                ->color('primary');
        } else {
            $stats[] = Stat::make('Пользователей', $usersCount)
                ->description('В организации')
                ->descriptionIcon('heroicon-m-users')
                ->color('primary');
        }

        return $stats;
    }

    private function getUsersCount($user): int
    {
        if ($user?->is_super_admin) {
            return User::count();
        }

        return User::where('tenant_id', $user?->tenant_id)->count();
    }
}
