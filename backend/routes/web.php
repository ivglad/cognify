<?php

use App\Services\DedocService;
use App\Http\Controllers\DedocController;
use Illuminate\Support\Facades\Route;

Route::get('/', function () {
    return view('welcome');
});

Route::get('/dedoc', [DedocController::class, 'index'])->name('dedoc.index');