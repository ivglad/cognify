<?php

namespace App\Models;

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
    use HasFactory, InteractsWithMedia, HasRoles;

    protected $fillable = [
        'name',
        'user_id',
        'processing_status',
        'parsed_content',
        'processing_error',
        'processed_at',
        'rag_document_id',
        'rag_job_id',
        'rag_status',
        'rag_error',
        'rag_indexed_at',
    ];

    protected $casts = [
        'parsed_content' => 'array',
        'processed_at' => 'datetime',
        'rag_indexed_at' => 'datetime',
    ];

    public function user(): BelongsTo
    {
        return $this->belongsTo(User::class);
    }

    protected static function boot()
    {
        parent::boot();
        
        static::creating(function ($document) {
            $document->user_id = auth()->id();
        });
    }
} 