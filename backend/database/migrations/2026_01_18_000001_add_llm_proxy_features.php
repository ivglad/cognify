<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

/**
 * Миграция для поддержки LLM Proxy маршрутизации.
 * 
 * Создаёт таблицы:
 * - llm_proxy_models: кэш доступных моделей из llm-proxy
 * - llm_routing_profiles: профили маршрутизации LLM запросов
 * 
 * Добавляет колонку model в ai_usage_events для отслеживания статистики.
 */
return new class extends Migration
{
    public function up(): void
    {
        // Кэш моделей из llm-proxy
        Schema::create('llm_proxy_models', function (Blueprint $table) {
            $table->id();
            $table->string('name')->unique();
            $table->string('status')->default('unknown');
            $table->json('metadata')->nullable();
            $table->timestamp('last_seen_at')->nullable();
            $table->timestamps();
        });

        // Профили маршрутизации LLM
        Schema::create('llm_routing_profiles', function (Blueprint $table) {
            $table->id();
            $table->string('model_name');
            $table->string('provider_type')->default('proxy');
            $table->string('provider')->default('proxy');
            $table->string('base_url')->nullable();
            $table->unsignedInteger('priority')->default(0);
            $table->boolean('is_enabled')->default(true);
            $table->boolean('is_system')->default(false);
            $table->timestamps();

            $table->unique(['model_name']);
            $table->index(['provider_type', 'is_enabled', 'priority']);
        });

        // Добавляем поле model в ai_usage_events для статистики
        Schema::table('ai_usage_events', function (Blueprint $table) {
            $table->string('model')->nullable()->after('operation');
            $table->index(['model', 'occurred_at']);
        });
    }

    public function down(): void
    {
        Schema::table('ai_usage_events', function (Blueprint $table) {
            $table->dropIndex(['model', 'occurred_at']);
            $table->dropColumn('model');
        });

        Schema::dropIfExists('llm_routing_profiles');
        Schema::dropIfExists('llm_proxy_models');
    }
};
