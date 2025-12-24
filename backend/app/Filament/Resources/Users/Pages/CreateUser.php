<?php

namespace App\Filament\Resources\Users\Pages;

use App\Filament\Resources\Users\UserResource;
use Filament\Resources\Pages\CreateRecord;

class CreateUser extends CreateRecord
{
    protected static string $resource = UserResource::class;

    /**
     * Автоматическая установка tenant_id для обычных админов
     * Супер-админы могут выбирать организацию в форме
     */
    protected function mutateFormDataBeforeCreate(array $data): array
    {
        $user = auth()->user();

        // Если обычный админ и tenant_id не установлен, берём из текущего пользователя
        if (!$user?->is_super_admin && $user?->tenant_id) {
            $data['tenant_id'] = $user->tenant_id;
        }

        return $data;
    }
}
