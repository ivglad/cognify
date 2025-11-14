<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::table('documents', function (Blueprint $table) {
            $table->string('rag_document_id')->nullable()->after('user_id');
            $table->string('rag_job_id')->nullable()->after('rag_document_id');
            $table->string('rag_status')->default('pending')->after('rag_job_id');
            $table->text('rag_error')->nullable()->after('rag_status');
            $table->timestamp('rag_indexed_at')->nullable()->after('rag_error');
        });
    }

    public function down(): void
    {
        Schema::table('documents', function (Blueprint $table) {
            $table->dropColumn(['rag_document_id', 'rag_job_id', 'rag_status', 'rag_error', 'rag_indexed_at']);
        });
    }
};
