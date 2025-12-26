<?php

/*
 * Конфигурация Livewire.
 * Лимит загрузки читается из UPLOAD_MAX_SIZE_MB + 2 МБ запаса.
 */

$maxSizeMb = (int) env('UPLOAD_MAX_SIZE_MB', 30);
// Добавляем 2 МБ запаса для метаданных Livewire
$maxSizeKb = ($maxSizeMb + 2) * 1024;

return [
    /*
    |--------------------------------------------------------------------------
    | Временные файлы загрузки
    |--------------------------------------------------------------------------
    |
    | Livewire использует временную директорию для загрузки файлов.
    | Лимит загрузки читается из UPLOAD_MAX_SIZE_MB + 2 МБ запаса.
    |
    */
    'temporary_file_upload' => [
        'disk' => null, // Используем default disk
        'rules' => ['required', 'file', "max:{$maxSizeKb}"],
        'directory' => null,
        'middleware' => null,
        'preview_mimes' => [
            'png', 'gif', 'bmp', 'svg', 'wav', 'mp4',
            'mov', 'avi', 'wmv', 'mp3', 'm4a',
            'jpg', 'jpeg', 'mpga', 'webp', 'wma',
        ],
        'max_upload_time' => 5, // Максимум 5 минут на загрузку
        'cleanup' => true, // Очистка временных файлов
    ],
];
