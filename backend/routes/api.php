<?php

use Illuminate\Support\Facades\Route;

Route::get('/health', function () {
    return response()->json([
        'success' => true,
        'service' => 'docwise-api',
        'version' => '1.0.0',
        'timestamp' => now()->toISOString(),
    ]);
});

Route::prefix('auth')->group(base_path('routes/api/auth.php'));
Route::prefix('audio')->group(base_path('routes/api/audio.php'));
Route::prefix('chat')->middleware('auth:sanctum')->group(base_path('routes/api/chat.php'));
Route::prefix('telegram')->group(base_path('routes/api/telegram.php'));
Route::prefix('documents')->middleware('auth:sanctum')->group(base_path('routes/api/documents.php'));
Route::prefix('yandex')->group(base_path('routes/api/yandex.php'));