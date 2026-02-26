<?php

use App\Http\Controllers\PublicDemoAccessController;
use Illuminate\Support\Facades\Route;

Route::post('/demo-access', [PublicDemoAccessController::class, 'store']);
