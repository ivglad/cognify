<?php

use App\Http\Controllers\AudioController;
use Illuminate\Support\Facades\Route;

Route::post('/', [AudioController::class, 'store']);
