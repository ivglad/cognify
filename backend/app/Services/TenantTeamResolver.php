<?php

namespace App\Services;

use Spatie\Permission\Contracts\TeamResolver;

class TenantTeamResolver implements TeamResolver
{
    /**
     * Возвращает tenant_id текущего пользователя для фильтрации ролей/разрешений
     */
    public function getTeamId(): ?int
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
