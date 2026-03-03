<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::table('documents', function (Blueprint $table) {
            $table->dropUnique('documents_content_hash_unique');
            $table->unique(['tenant_id', 'content_hash'], 'documents_tenant_content_hash_unique');
        });
    }

    public function down(): void
    {
        Schema::table('documents', function (Blueprint $table) {
            $table->dropUnique('documents_tenant_content_hash_unique');
            $table->unique('content_hash', 'documents_content_hash_unique');
        });
    }
};
