<?php

namespace App\Http\Middleware;

use App\Services\TenantTeamResolver;
use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

class SetPermissionTeam
{
    public function handle(Request $request, Closure $next): Response
    {
        TenantTeamResolver::setCurrentTenant();

        return $next($request);
    }
}
