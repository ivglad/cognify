<?php

use App\Services\LlmProxyService;
use Illuminate\Foundation\Inspiring;
use Illuminate\Support\Facades\Artisan;
use Illuminate\Support\Facades\Schedule;

Artisan::command('inspire', function () {
    $this->comment(Inspiring::quote());
})->purpose('Display an inspiring quote');

Schedule::call(function () {
    app(LlmProxyService::class)->syncModels();
})
    ->everyMinute()
    ->name('sync-llm-proxy-models')
    ->withoutOverlapping();

Schedule::command('demo:expire-access')
    ->hourly()
    ->name('expire-demo-access')
    ->withoutOverlapping();
