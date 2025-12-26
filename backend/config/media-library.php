<?php

return [
    /*
     * Диск по умолчанию для хранения медиафайлов.
     * Используем 'tenants' для per-tenant структуры.
     */
    'disk_name' => env('MEDIA_DISK', 'tenants'),

    /*
     * Максимальный размер загружаемого файла в байтах.
     * Читается из env UPLOAD_MAX_SIZE_MB, по умолчанию 30 МБ.
     */
    'max_file_size' => (int) env('UPLOAD_MAX_SIZE_MB', 30) * 1024 * 1024,

    /*
     * Кастомный генератор путей для multi-tenant структуры.
     * Формирует пути вида: {tenant_id}/documents/{media_id}/
     */
    'path_generator' => App\Support\TenantPathGenerator::class,

    /*
     * Модель для хранения медиа-записей.
     */
    'media_model' => Spatie\MediaLibrary\MediaCollections\Models\Media::class,

    /*
     * Использовать очереди для генерации конверсий.
     */
    'queue_conversions_by_default' => env('QUEUE_CONVERSIONS_BY_DEFAULT', true),

    /*
     * Имя очереди для конверсий.
     */
    'queue_name' => env('MEDIA_QUEUE_NAME', ''),

    /*
     * Соединение очереди для конверсий.
     */
    'queue_connection_name' => env('MEDIA_QUEUE_CONNECTION', env('QUEUE_CONNECTION', 'sync')),

    /*
     * Класс генератора имён файлов.
     */
    'file_namer' => Spatie\MediaLibrary\Support\FileNamer\DefaultFileNamer::class,

    /*
     * Генератор URL для медиафайлов.
     */
    'url_generator' => Spatie\MediaLibrary\Support\UrlGenerator\DefaultUrlGenerator::class,

    /*
     * Конвертер изображений.
     */
    'image_driver' => env('IMAGE_DRIVER', 'gd'),

    /*
     * Оптимизаторы изображений (отключены для документов).
     */
    'image_optimizers' => [],

    /*
     * Генераторы responsive images.
     */
    'responsive_images' => [],

    /*
     * Временный каталог для загрузок.
     */
    'temporary_directory_path' => null,

    /*
     * Префикс для URL.
     */
    'prefix' => env('MEDIA_PREFIX', ''),
];
