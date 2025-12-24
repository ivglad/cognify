<?php

use App\Http\Controllers\AudioController;
use Illuminate\Support\Facades\Route;

Route::post('/', [AudioController::class, 'store']);
Route::post('/upload', [AudioController::class, 'upload']);
Route::get('/{path}', [AudioController::class, 'stream'])->where('path', '.*');
