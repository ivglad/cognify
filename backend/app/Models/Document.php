<?php

namespace App\Models;

use App\Enums\DocumentStatus;
use App\Traits\BelongsToTenant;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\BelongsToMany;
use Illuminate\Database\Eloquent\Relations\HasMany;
use Spatie\MediaLibrary\HasMedia;
use Spatie\MediaLibrary\InteractsWithMedia;
use Spatie\Permission\Traits\HasRoles;

class Document extends Model implements HasMedia
{
    use HasFactory, InteractsWithMedia, HasRoles, BelongsToTenant;

    protected $fillable = [
        'name',
        'user_id',
        'tenant_id',
        'upload_batch_id',
        'content_hash',
        'rag_document_id',
        'rag_job_id',
        'rag_status',
        'rag_error',
        'rag_indexed_at',
    ];

    protected $casts = [
        'rag_indexed_at' => 'datetime',
        'rag_status' => DocumentStatus::class,
    ];

    public function user(): BelongsTo
    {
        return $this->belongsTo(User::class);
    }

    public function uploadBatch(): BelongsTo
    {
        return $this->belongsTo(DocumentUploadBatch::class, 'upload_batch_id');
    }

    protected static function boot()
    {
        parent::boot();
        
        static::creating(function ($document) {
            $document->user_id = auth()->id();
        });
    }
} 