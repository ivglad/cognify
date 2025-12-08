<?php

namespace App\Facades;

use Illuminate\Support\Facades\Facade;

/**
 * @method static ?string generateResponse(string $context, string $question)
 * @method static array transcribe(string $filePath, string $language = 'ru-RU')
 * @method static bool speechKitHealth()
 *
 * @see \App\Services\YandexService
 */
class Yandex extends Facade
{
    protected static function getFacadeAccessor(): string
    {
        return 'yandex.service';
    }
}
