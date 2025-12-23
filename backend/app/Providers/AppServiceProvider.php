<?php

namespace App\Providers;

use App\Models\Document;
use App\Services\AudioConverterService;
use App\Services\RAGService;
use App\Services\YandexService;
use App\Observers\DocumentObserver;
use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Register any application services.
     */
    public function register(): void
    {
        $this->app->singleton('rag.service', function ($app) {
            return new RAGService();
        });

        $this->app->singleton('yandex.service', function ($app) {
            return new YandexService();
        });

        $this->app->singleton(AudioConverterService::class, function ($app) {
            return new AudioConverterService();
        });
    }

    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        Document::observe(DocumentObserver::class);
    }
}
