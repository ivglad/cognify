<?php

use App\Http\Controllers\TelegramController;
use Illuminate\Support\Facades\Route;

Route::post('/register', [TelegramController::class, 'register']);
Route::post('/user-info', [TelegramController::class, 'getUserInfo']);