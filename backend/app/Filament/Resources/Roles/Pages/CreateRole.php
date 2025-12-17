<?php

namespace App\Filament\Resources\Roles\Pages;

use App\Filament\Resources\Roles\RoleResource;
use Filament\Resources\Pages\CreateRecord;

class CreateRole extends CreateRecord
{
    protected static string $resource = RoleResource::class;

    protected function mutateFormDataBeforeCreate(array $data): array
    {
        // Если не супер-админ, автоматически привязываем к своему tenant'у
        $user = auth()->user();
        if (!$user?->is_super_admin && $user?->tenant_id) {
            $data['tenant_id'] = $user->tenant_id;
        }

        // Устанавливаем guard_name по умолчанию
        $data['guard_name'] = $data['guard_name'] ?? 'web';

        return $data;
    }
}
