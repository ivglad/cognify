<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('demo_settings', function (Blueprint $table) {
            $table->id();
            $table->boolean('is_enabled')->default(true);
            $table->string('api_key', 191)->nullable();
            $table->unsignedSmallInteger('days')->default(3);
            $table->unsignedSmallInteger('cooldown_hours')->default(72);
            $table->unsignedSmallInteger('throttle_per_hour')->default(10);
            $table->unsignedSmallInteger('throttle_per_day')->default(30);
            $table->json('limits')->nullable();
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('demo_settings');
    }
};
