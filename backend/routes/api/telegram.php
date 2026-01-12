<?php

use App\Http\Controllers\TelegramController;
use App\Http\Controllers\TelegramBotController;
use App\Http\Controllers\DocumentController;
use Illuminate\Support\Facades\Route;

Route::post('/register', [TelegramController::class, 'register']);
Route::post('/user-info', [TelegramController::class, 'getUserInfo']);

// Internal API для Python сервиса
Route::prefix('bots')->group(function () {
    Route::get('/active', [TelegramBotController::class, 'getActiveBots']);
    Route::patch('/{telegramBot}/status', [TelegramBotController::class, 'updateStatus']);
});

Route::get('/documents', [DocumentController::class, 'list']);