<?php

use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;

Route::get('/user', function (Request $request) {
    return $request->user();
})->middleware('auth:sanctum');

Route::get('/health', function () {
    return response()->json([
        'success' => true,
        'service' => 'docwise-api',
        'version' => '1.0.0',
        'timestamp' => now()->toISOString(),
    ]);
});

Route::prefix('chat')->group(base_path('routes/api/chat.php'));
Route::prefix('telegram')->group(base_path('routes/api/telegram.php'));
Route::prefix('documents')->group(base_path('routes/api/documents.php'));
Route::prefix('dedoc')->group(base_path('routes/api/dedoc.php'));
Route::prefix('yandex')->group(base_path('routes/api/yandex.php'));