<?php

namespace App\Support;

use Spatie\MediaLibrary\MediaCollections\Models\Media;
use Spatie\MediaLibrary\Support\PathGenerator\PathGenerator;

/**
 * Генератор путей для Spatie MediaLibrary с поддержкой multi-tenant.
 * Сохраняет файлы в структуру: tenants/{tenant_id}/documents/{media_id}/
 */
class TenantPathGenerator implements PathGenerator
{
    /**
     * Возвращает путь для хранения медиафайла.
     * Формат: {tenant_id}/documents/{media_id}/
     */
    public function getPath(Media $media): string
    {
        return $this->getBasePath($media) . '/';
    }

    /**
     * Возвращает путь для хранения конверсий медиафайла.
     */
    public function getPathForConversions(Media $media): string
    {
        return $this->getBasePath($media) . '/conversions/';
    }

    /**
     * Возвращает путь для хранения responsive images.
     */
    public function getPathForResponsiveImages(Media $media): string
    {
        return $this->getBasePath($media) . '/responsive-images/';
    }

    /**
     * Формирует базовый путь с учётом tenant_id модели.
     */
    protected function getBasePath(Media $media): string
    {
        $tenantId = $this->getTenantId($media);
        $collection = $media->collection_name ?: 'default';
        
        return "{$tenantId}/{$collection}/{$media->id}";
    }

    /**
     * Извлекает tenant_id из связанной модели.
     * Если tenant_id отсутствует, использует 'default'.
     */
    protected function getTenantId(Media $media): string
    {
        $model = $media->model;
        
        if ($model && method_exists($model, 'getTenantIdForRag')) {
            return $model->getTenantIdForRag();
        }
        
        if ($model && isset($model->tenant_id)) {
            return (string) $model->tenant_id;
        }
        
        return 'default';
    }
}
