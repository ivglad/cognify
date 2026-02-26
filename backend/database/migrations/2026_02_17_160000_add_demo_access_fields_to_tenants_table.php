<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::table('tenants', function (Blueprint $table) {
            $table->string('access_type', 20)->default('regular')->after('is_active');
            $table->string('access_status', 20)->default('active')->after('access_type');
            $table->timestamp('access_expires_at')->nullable()->after('access_status');
            $table->json('limits_json')->nullable()->after('access_expires_at');
            $table->string('external_source', 100)->nullable()->after('limits_json');
            $table->string('external_request_id', 191)->nullable()->after('external_source');

            $table->index('access_type');
            $table->index('access_status');
            $table->index('access_expires_at');
            $table->index(['external_source', 'external_request_id'], 'tenants_external_request_index');
        });
    }

    public function down(): void
    {
        Schema::table('tenants', function (Blueprint $table) {
            $table->dropIndex(['access_type']);
            $table->dropIndex(['access_status']);
            $table->dropIndex(['access_expires_at']);
            $table->dropIndex('tenants_external_request_index');

            $table->dropColumn([
                'access_type',
                'access_status',
                'access_expires_at',
                'limits_json',
                'external_source',
                'external_request_id',
            ]);
        });
    }
};
