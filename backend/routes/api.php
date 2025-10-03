<?php

use App\Http\Controllers\DedocController;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;

Route::get('/user', function (Request $request) {
    return $request->user();
})->middleware('auth:sanctum');


Route::post('/dedoc/parse', [DedocController::class, 'parse'])->name('api.dedoc.parse');
Route::get('/dedoc/version', [DedocController::class, 'version'])->name('api.dedoc.version');

