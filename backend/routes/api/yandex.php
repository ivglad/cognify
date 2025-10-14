<?php

use App\Http\Controllers\YandexController;
use Illuminate\Support\Facades\Route;


Route::post('/generate', [YandexController::class, 'generate']);
Route::get('/status', [YandexController::class, 'status']);
