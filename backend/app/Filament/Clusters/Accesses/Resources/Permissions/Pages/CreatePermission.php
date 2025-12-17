<?php

namespace App\Filament\Clusters\Accesses\Resources\Permissions\Pages;

use App\Filament\Clusters\Accesses\Resources\Permissions\PermissionResource;
use Filament\Resources\Pages\CreateRecord;

class CreatePermission extends CreateRecord
{
    protected static string $resource = PermissionResource::class;

    protected function mutateFormDataBeforeCreate(array $data): array
    {
        // Если не супер-админ, автоматически привязываем к своему tenant'у
        $user = auth()->user();
        if (!$user?->is_super_admin && $user?->tenant_id) {
            $data['tenant_id'] = $user->tenant_id;
        }

        return $data;
    }
}
