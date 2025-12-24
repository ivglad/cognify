<?php

namespace App\Filament\Resources\Documents\Pages;

use App\Filament\Resources\Documents\DocumentResource;
use Filament\Resources\Pages\CreateRecord;

class CreateDocument extends CreateRecord
{
    protected static string $resource = DocumentResource::class;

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
