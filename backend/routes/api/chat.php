<?php

use App\Http\Controllers\ChatHistoryController;
use Illuminate\Support\Facades\Route;


Route::post('/send-message', [ChatHistoryController::class, 'sendMessage']);
Route::post('/answer', [ChatHistoryController::class, 'answer']);
Route::get('/history', [ChatHistoryController::class, 'getChatHistory']);
Route::get('/context', [ChatHistoryController::class, 'getChatContext']);
Route::delete('/history', [ChatHistoryController::class, 'clearHistory']);
Route::post('/transcribe/{id}', [ChatHistoryController::class, 'transcribe']);