<?php

namespace App\Repositories;

use App\Models\Document;
use App\Models\User;
use Illuminate\Database\Eloquent\Collection;

class DocumentRepository
{
    public function list(User $user): Collection
    {
        return Document::where('tenant_id', $user->tenant_id)
            ->where(function ($query) use ($user) {
                $query->whereHas('roles', function ($roleQuery) use ($user) {
                        $roleQuery->whereIn('name', $user->getRoleNames());
                    })
                    ->orWhereHas('permissions', function ($permQuery) use ($user) {
                        $permQuery->whereIn('name', $user->getPermissionNames());
                    })
                    ->orWhere(function ($q) {
                        $q->doesntHave('roles')->doesntHave('permissions');
                    });
            })
            ->with(['user:id,name,email', 'roles', 'permissions'])
            ->orderBy('created_at', 'desc')
            ->get();
    }
}