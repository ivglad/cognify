<?php

use Illuminate\Support\Facades\Route;
use App\Http\Controllers\ChatHistoryController;

Route::get('/health', function () {
    return response()->json([
        'success' => true,
        'service' => 'docwise-api',
        'version' => '1.0.0',
        'timestamp' => now()->toISOString(),
    ]);
});

Route::prefix('public')->group(base_path('routes/api/public.php'));
Route::prefix('auth')->group(base_path('routes/api/auth.php'));
Route::prefix('audio')->group(base_path('routes/api/audio.php'));
Route::prefix('chat')->group(function () {
    // Публичные (для Telegram бота, защищены логикой внутри контроллера по telegram_id)
    Route::post('/send-message', [ChatHistoryController::class, 'sendMessage']);
    
    // Защищенные Sanctum (для фронтенда)
    Route::middleware('auth:sanctum')->group(function () {
        Route::get('/history', [ChatHistoryController::class, 'getChatHistory']);
        Route::get('/context', [ChatHistoryController::class, 'getChatContext']);
        Route::delete('/history', [ChatHistoryController::class, 'clearHistory']);
        Route::post('/answer', [ChatHistoryController::class, 'answer']);
        Route::post('/transcribe/{id}', [ChatHistoryController::class, 'transcribe']);
    });
});
Route::prefix('telegram')->group(base_path('routes/api/telegram.php'));
Route::prefix('documents')->middleware('auth:sanctum')->group(base_path('routes/api/documents.php'));
Route::prefix('yandex')->group(base_path('routes/api/yandex.php'));
Route::prefix('admin')->middleware('auth:sanctum')->group(base_path('routes/api/admin.php'));