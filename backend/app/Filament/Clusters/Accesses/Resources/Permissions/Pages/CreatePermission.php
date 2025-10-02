<?php

namespace App\Filament\Clusters\Accesses\Resources\Permissions\Pages;

use App\Filament\Clusters\Accesses\Resources\Permissions\PermissionResource;
use Filament\Resources\Pages\CreateRecord;

class CreatePermission extends CreateRecord
{
    protected static string $resource = PermissionResource::class;
}
