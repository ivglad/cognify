<?php

use Illuminate\Foundation\Application;
use Illuminate\Foundation\Configuration\Exceptions;
use Illuminate\Foundation\Configuration\Middleware;
use Illuminate\Http\Request;
use App\Exceptions\DemoAccessException;

return Application::configure(basePath: dirname(__DIR__))
    ->withRouting(
        web: __DIR__.'/../routes/web.php',
        api: __DIR__.'/../routes/api.php',
        commands: __DIR__.'/../routes/console.php',
        health: '/up',
    )
    ->withMiddleware(function (Middleware $middleware): void {
        $trustedProxyHeaders = 0;

        foreach ([
            'HEADER_X_FORWARDED_FOR',
            'HEADER_X_FORWARDED_HOST',
            'HEADER_X_FORWARDED_PORT',
            'HEADER_X_FORWARDED_PROTO',
            'HEADER_X_FORWARDED_PREFIX',
        ] as $headerConstant) {
            $constantName = Request::class.'::'.$headerConstant;

            if (defined($constantName)) {
                $trustedProxyHeaders |= constant($constantName);
            }
        }

        $middleware->trustProxies(at: '*', headers: $trustedProxyHeaders);
        $middleware->appendToGroup('web', \App\Http\Middleware\SetPermissionTeam::class);
        $middleware->appendToGroup('api', \App\Http\Middleware\SetPermissionTeam::class);
    })
    ->withExceptions(function (Exceptions $exceptions): void {
        $exceptions->render(function (DemoAccessException $exception) {
            return response()->json($exception->toArray(), $exception->status);
        });
    })->create();
