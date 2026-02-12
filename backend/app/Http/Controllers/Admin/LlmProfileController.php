<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Models\AiUsageEvent;
use App\Models\LlmProxyModel;
use App\Models\LlmSettings;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;

class LlmProfileController extends Controller
{
    /**
     * Получить список LLM профилей с пагинацией
     */
    public function index(Request $request): JsonResponse
    {
        $query = LlmSettings::query()->with('proxyModel');

        // Поиск
        if ($search = $request->query('search')) {
            $query->where('model_name', 'ilike', "%{$search}%");
        }

        // Сортировка
        $sort = $request->query('sort', 'priority');
        $direction = str_starts_with($sort, '-') ? 'desc' : 'asc';
        $column = ltrim($sort, '-');

        $allowedSorts = ['model_name', 'priority', 'is_enabled', 'created_at'];
        if (in_array($column, $allowedSorts)) {
            $query->orderBy($column, $direction);
        }

        $perPage = min((int) $request->query('per_page', 15), 100);
        $paginated = $query->paginate($perPage);

        // Получаем статистику использования (колонка называется 'model')
        $stats = AiUsageEvent::query()
            ->select('model')
            ->selectRaw('SUM(requests_count) as requests_count')
            ->selectRaw('SUM(total_tokens) as tokens_count')
            ->groupBy('model')
            ->get()
            ->keyBy('model');

        $profiles = collect($paginated->items())->map(fn($p) => $this->formatProfile($p, $stats));

        return response()->json([
            'success' => true,
            'data' => $profiles,
            'meta' => [
                'current_page' => $paginated->currentPage(),
                'last_page' => $paginated->lastPage(),
                'per_page' => $paginated->perPage(),
                'total' => $paginated->total(),
            ],
        ]);
    }

    /**
     * Получить LLM профиль по ID
     */
    public function show(int $id): JsonResponse
    {
        $profile = LlmSettings::with('proxyModel')->findOrFail($id);

        $stats = AiUsageEvent::query()
            ->where('model', $profile->model_name)
            ->selectRaw('SUM(requests_count) as requests_count, SUM(total_tokens) as tokens_count')
            ->first();

        return response()->json([
            'success' => true,
            'data' => $this->formatProfile($profile, collect([$profile->model_name => $stats])),
        ]);
    }

    /**
     * Создать LLM профиль
     */
    public function store(Request $request): JsonResponse
    {
        $validated = $request->validate([
            'model_name' => 'required|string|max:255|unique:llm_settings,model_name',
            'priority' => 'required|integer|min:0',
        ]);

        $profile = LlmSettings::create([
            'model_name' => $validated['model_name'],
            'priority' => $validated['priority'],
            'provider_type' => LlmSettings::PROVIDER_TYPE_PROXY,
            'provider' => LlmSettings::PROVIDER_PROXY,
            'is_enabled' => true,
            'is_system' => false,
        ]);

        $profile->load('proxyModel');

        return response()->json([
            'success' => true,
            'data' => $this->formatProfile($profile, collect()),
        ], 201);
    }

    /**
     * Обновить LLM профиль
     */
    public function update(Request $request, int $id): JsonResponse
    {
        $profile = LlmSettings::findOrFail($id);

        $validated = $request->validate([
            'model_name' => 'sometimes|required|string|max:255|unique:llm_settings,model_name,' . $id,
            'priority' => 'sometimes|required|integer|min:0',
            'is_enabled' => 'sometimes|boolean',
        ]);

        $profile->update($validated);
        $profile->load('proxyModel');

        $stats = AiUsageEvent::query()
            ->where('model', $profile->model_name)
            ->selectRaw('SUM(requests_count) as requests_count, SUM(total_tokens) as tokens_count')
            ->first();

        return response()->json([
            'success' => true,
            'data' => $this->formatProfile($profile, collect([$profile->model_name => $stats])),
        ]);
    }

    /**
     * Удалить LLM профиль
     */
    public function destroy(int $id): JsonResponse
    {
        $profile = LlmSettings::findOrFail($id);

        if ($profile->is_system) {
            return response()->json([
                'success' => false,
                'message' => 'Нельзя удалить системный профиль',
            ], 403);
        }

        $profile->delete();

        return response()->json([
            'success' => true,
            'message' => 'Профиль удалён',
        ]);
    }

    /**
     * Получить список доступных моделей для выпадающего списка
     */
    public function availableModels(): JsonResponse
    {
        // Модели из llm-proxy (доступные)
        $proxyModels = LlmProxyModel::query()
            ->where('status', 'available')
            ->whereNotIn('name', LlmSettings::YANDEX_MODELS)
            ->orderBy('name')
            ->get()
            ->map(fn($model) => [
                'name' => $model->name,
                'label' => sprintf('%s (%s)', $model->name, data_get($model->metadata, 'owned_by', '-')),
                'provider' => data_get($model->metadata, 'owned_by'),
                'is_system' => false,
            ]);

        // Системные модели Yandex
        $yandexModels = collect(LlmSettings::YANDEX_MODELS)->map(fn($name) => [
            'name' => $name,
            'label' => $name . ' (Yandex)',
            'provider' => 'yandex',
            'is_system' => true,
        ]);

        return response()->json([
            'success' => true,
            'data' => [
                'proxy' => $proxyModels->values(),
                'system' => $yandexModels->values(),
            ],
        ]);
    }

    /**
     * Получить системные настройки (лимиты токенов)
     */
    public function getSystemSettings(): JsonResponse
    {
        $settings = LlmSettings::where('is_system', true)->firstOrFail();

        return response()->json([
            'success' => true,
            'data' => [
                'context_token_limit' => $settings->context_token_limit,
                'history_token_limit' => $settings->history_token_limit,
            ],
        ]);
    }

    /**
     * Обновить системные настройки
     */
    public function updateSystemSettings(Request $request): JsonResponse
    {
        $validated = $request->validate([
            'context_token_limit' => 'required|integer|min:256|max:65536',
            'history_token_limit' => 'required|integer|min:0|max:65536',
        ]);

        $settings = LlmSettings::where('is_system', true)->firstOrFail();
        $settings->update($validated);

        return response()->json([
            'success' => true,
            'data' => [
                'context_token_limit' => $settings->context_token_limit,
                'history_token_limit' => $settings->history_token_limit,
            ],
            'message' => 'Настройки обновлены',
        ]);
    }

    /**
     * Форматировать профиль для ответа
     */
    private function formatProfile(LlmSettings $profile, $stats): array
    {
        $modelStats = $stats->get($profile->model_name);

        return [
            'id' => $profile->id,
            'model_name' => $profile->model_name,
            'provider_type' => $profile->provider_type,
            'provider' => $profile->provider,
            'base_url' => $profile->base_url,
            'priority' => $profile->priority,
            'is_enabled' => $profile->is_enabled,
            'is_system' => $profile->is_system,
            'proxy_model' => $profile->proxyModel ? [
                'status' => $profile->proxyModel->status ?? 'unknown',
                'metadata' => [
                    'owned_by' => $profile->proxyModel->owned_by ?? null,
                ],
                'last_seen_at' => $profile->proxyModel->last_seen_at?->toISOString(),
            ] : null,
            'requests_count' => (int) ($modelStats?->requests_count ?? 0),
            'tokens_count' => (int) ($modelStats?->tokens_count ?? 0),
        ];
    }
}
