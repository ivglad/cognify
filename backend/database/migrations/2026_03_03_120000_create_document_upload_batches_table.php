<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('document_upload_batches', function (Blueprint $table) {
            $table->id();
            $table->foreignId('tenant_id')->constrained()->cascadeOnDelete();
            $table->foreignId('user_id')->nullable()->constrained()->nullOnDelete();
            $table->string('status')->default('processing')->index();
            $table->unsignedInteger('total_files')->default(0);
            $table->unsignedInteger('accepted_files')->default(0);
            $table->unsignedInteger('rejected_files')->default(0);
            $table->unsignedInteger('indexed_files')->default(0);
            $table->unsignedInteger('error_files')->default(0);
            $table->timestamps();
        });

        Schema::table('documents', function (Blueprint $table) {
            $table->foreignId('upload_batch_id')
                ->nullable()
                ->after('tenant_id')
                ->constrained('document_upload_batches')
                ->nullOnDelete();
            $table->index('upload_batch_id');
        });
    }

    public function down(): void
    {
        Schema::table('documents', function (Blueprint $table) {
            $table->dropForeign(['upload_batch_id']);
            $table->dropIndex(['upload_batch_id']);
            $table->dropColumn('upload_batch_id');
        });

        Schema::dropIfExists('document_upload_batches');
    }
};
