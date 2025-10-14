<?php

use App\Http\Controllers\DedocController;
use Illuminate\Support\Facades\Route;

Route::post('/parse', [DedocController::class, 'parse'])->name('dedoc.parse');
Route::post('/parse-async', [DedocController::class, 'parseAsync'])->name('dedoc.parse-async');
Route::get('/status/{document}', [DedocController::class, 'status'])->name('dedoc.status');
Route::get('/version', [DedocController::class, 'version'])->name('dedoc.version');