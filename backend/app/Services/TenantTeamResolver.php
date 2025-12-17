<?php

namespace App\Services;

use Spatie\Permission\PermissionRegistrar;

class TenantTeamResolver
{
    /**
     * Устанавливает tenant_id для фильтрации ролей/разрешений
     */
    public static function setCurrentTenant(): void
    {
        if (!auth()->check()) {
            return;
        }

        $user = auth()->user();

        // Супер-админ работает без ограничений по tenant
        if ($user->is_super_admin) {
            app(PermissionRegistrar::class)->setPermissionsTeamId(null);
            return;
        }

        if ($user->tenant_id) {
            app(PermissionRegistrar::class)->setPermissionsTeamId($user->tenant_id);
        }
    }

    /**
     * Получить текущий tenant_id
     */
    public static function getCurrentTenantId(): ?int
    {
        if (!auth()->check()) {
            return null;
        }

        $user = auth()->user();

        if ($user->is_super_admin) {
            return null;
        }

        return $user->tenant_id;
    }
}
