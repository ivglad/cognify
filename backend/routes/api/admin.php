<?php

use App\Http\Controllers\Admin\ChatController;
use App\Http\Controllers\Admin\DashboardController;
use App\Http\Controllers\Admin\DemoSettingsController;
use App\Http\Controllers\Admin\DocumentController;
use App\Http\Controllers\Admin\LlmProfileController;
use App\Http\Controllers\Admin\PermissionController;
use App\Http\Controllers\Admin\RoleController;
use App\Http\Controllers\Admin\TelegramBotController;
use App\Http\Controllers\Admin\TenantController;
use App\Http\Controllers\Admin\UserController;
use Illuminate\Support\Facades\Route;

// Dashboard
Route::prefix('dashboard')->group(function () {
    Route::get('/stats', [DashboardController::class, 'stats']);
    Route::get('/charts/messages', [DashboardController::class, 'messagesChart']);
    Route::get('/charts/resources', [DashboardController::class, 'resourcesChart']);
});

// Tenants (Organizations)
Route::apiResource('tenants', TenantController::class);

// Users
Route::get('users/roles', [UserController::class, 'roles']);
Route::apiResource('users', UserController::class);

// Roles (для Documents и других модулей)
Route::get('roles', [UserController::class, 'roles']);

// Documents
Route::post('documents/batch', [DocumentController::class, 'storeBatch']);
Route::get('documents/batch/{batchId}', [DocumentController::class, 'showBatch']);
Route::get('documents/{id}/download', [DocumentController::class, 'download']);
Route::apiResource('documents', DocumentController::class);

// Chats (Chat History)
Route::delete('chats', [ChatController::class, 'bulkDestroy']);
Route::apiResource('chats', ChatController::class)->only(['index', 'show', 'destroy']);

// Integrations
Route::prefix('integrations')->group(function () {
    Route::apiResource('telegram', TelegramBotController::class)->only(['index', 'show', 'update']);
    Route::post('telegram/{id}/reset', [TelegramBotController::class, 'reset']);
    Route::get('llm/available-models', [LlmProfileController::class, 'availableModels']);
    Route::get('llm/system-settings', [LlmProfileController::class, 'getSystemSettings']);
    Route::post('llm/system-settings', [LlmProfileController::class, 'updateSystemSettings']);
    Route::apiResource('llm', LlmProfileController::class);

    // Demo-доступ: управление настройками (только super admin)
    Route::get('demo-settings', [DemoSettingsController::class, 'show']);
    Route::put('demo-settings', [DemoSettingsController::class, 'update']);
    Route::get('demo-requests', [DemoSettingsController::class, 'requests']);
    Route::post('demo-requests', [DemoSettingsController::class, 'createManual']);
    Route::put('demo-requests/{id}', [DemoSettingsController::class, 'updateRequest']);
    Route::put('demo-requests/{id}/limits', [DemoSettingsController::class, 'updateLimits']);
    Route::put('demo-requests/{id}/unblock', [DemoSettingsController::class, 'unblock']);
    Route::delete('demo-requests/{id}', [DemoSettingsController::class, 'destroy']);
    Route::delete('demo-requests/{id}/force', [DemoSettingsController::class, 'forceDelete']);
});

// Access Control
Route::prefix('access')->group(function () {
    Route::get('roles/available-users', [RoleController::class, 'availableUsers']);
    Route::apiResource('roles', RoleController::class);
    Route::apiResource('permissions', PermissionController::class);
});
