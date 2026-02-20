<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('demo_requests', function (Blueprint $table) {
            $table->id();
            $table->string('company')->nullable();
            $table->string('name');
            $table->string('email_normalized');
            $table->string('phone_normalized')->nullable();
            $table->string('source', 100)->nullable();
            $table->json('utm')->nullable();
            $table->json('payload')->nullable();
            $table->string('ip_address', 45)->nullable();
            $table->text('user_agent')->nullable();
            $table->string('fingerprint_hash', 64)->nullable();
            $table->string('status', 30)->default('pending');
            $table->string('reason', 100)->nullable();
            $table->timestamp('cooldown_until')->nullable();
            $table->timestamp('processed_at')->nullable();
            $table->foreignId('tenant_id')->nullable()->constrained()->nullOnDelete();
            $table->foreignId('user_id')->nullable()->constrained()->nullOnDelete();
            $table->timestamps();

            $table->index('email_normalized');
            $table->index('status');
            $table->index(['fingerprint_hash', 'created_at']);
            $table->index(['email_normalized', 'created_at']);
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('demo_requests');
    }
};
