<?php

use App\Http\Controllers\UserController;
use Illuminate\Support\Facades\Route;

// Публичные роуты
Route::post('/register', [UserController::class, 'register']);
Route::post('/login', [UserController::class, 'login']);

// Защищённые роуты
Route::middleware('auth:sanctum')->group(function () {
    Route::post('/logout', [UserController::class, 'logout']);
    Route::get('/profile', [UserController::class, 'profile']);
    Route::get('/access-state', [UserController::class, 'accessState']);
});
