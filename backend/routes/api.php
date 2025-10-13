<?php

use App\Http\Controllers\DedocController;
use App\Http\Controllers\DocumentController;
use App\Http\Controllers\TelegramController;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;

Route::get('/user', function (Request $request) {
    return $request->user();
})->middleware('auth:sanctum');


Route::post('/dedoc/parse', [DedocController::class, 'parse'])->name('dedoc.parse');
Route::post('/dedoc/parse-async', [DedocController::class, 'parseAsync'])->name('dedoc.parse-async');
Route::get('/dedoc/status/{document}', [DedocController::class, 'status'])->name('dedoc.status');
Route::get('/dedoc/version', [DedocController::class, 'version'])->name('dedoc.version');

Route::prefix('telegram')->group(function () {
    Route::get('/health', function () {
        return response()->json([
            'success' => true,
        ]);
    });
    
    Route::post('/register', [TelegramController::class, 'register']);
    Route::post('/user-info', [TelegramController::class, 'getUserInfo']);
});

Route::get('/documents', [DocumentController::class, 'list']); //  for test