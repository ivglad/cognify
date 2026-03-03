<?php

namespace App\Http\Controllers\Admin;

use App\Http\Controllers\Controller;
use App\Models\AiUsageEvent;
use App\Models\ChatHistory;
use App\Models\Document;
use App\Models\User;
use App\Services\TenantAccessService;
use Carbon\Carbon;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class DashboardController extends Controller
{
    public function __construct(
        private readonly TenantAccessService $tenantAccessService,
    ) {}

    /**
     * Получить статистику для дашборда
     */
    public function stats(Request $request): JsonResponse
    {
        $tenantId = $request->query('tenant_id');
        $accessState = $this->tenantAccessService->getAccessStateForUser($request->user());

        $todayMessages = ChatHistory::query()
            ->when($tenantId, fn($q) => $q->where('tenant_id', $tenantId))
            ->whereDate('created_at', Carbon::today())
            ->count();

        $totalMessages = ChatHistory::query()
            ->when($tenantId, fn($q) => $q->where('tenant_id', $tenantId))
            ->count();

        $documentsCount = Document::query()
            ->when($tenantId, fn($q) => $q->where('tenant_id', $tenantId))
            ->count();

        $usersCount = User::query()
            ->when($tenantId, fn($q) => $q->where('tenant_id', $tenantId))
            ->count();

        return response()->json([
            'success' => true,
            'data' => [
                'today_messages' => $todayMessages,
                'total_messages' => $totalMessages,
                'documents_count' => $documentsCount,
                'users_count' => $usersCount,
                'demo_access' => $accessState['is_demo'] ? $accessState : null,
            ],
        ]);
    }

    /**
     * Получить данные для графика сообщений
     */
    public function messagesChart(Request $request): JsonResponse
    {
        $period = (int) $request->query('period', 7);
        $tenantId = $request->query('tenant_id');

        $startDate = Carbon::now()->subDays($period - 1)->startOfDay();

        // Получаем все сообщения за период одним запросом
        $messages = ChatHistory::selectRaw('DATE(created_at) as date, message_type, COUNT(*) as count')
            ->when($tenantId, fn($q) => $q->where('tenant_id', $tenantId))
            ->where('created_at', '>=', $startDate)
            ->groupBy('date', 'message_type')
            ->orderBy('date')
            ->get();

        // Генерируем даты
        $dates = collect();
        for ($i = 0; $i < $period; $i++) {
            $dates->push($startDate->copy()->addDays($i)->format('Y-m-d'));
        }

        $textData = [];
        $voiceData = [];
        $ragData = [];

        foreach ($dates as $date) {
            $textData[] = (int) ($messages->where('date', $date)->where('message_type', 'text')->first()?->count ?? 0);
            $voiceData[] = (int) ($messages->where('date', $date)->where('message_type', 'voice')->first()?->count ?? 0);
            $ragData[] = (int) ($messages->where('date', $date)->where('message_type', 'rag')->first()?->count ?? 0);
        }

        $labels = $dates->map(fn($date) => Carbon::parse($date)->format('d.m'))->toArray();

        return response()->json([
            'success' => true,
            'data' => [
                'labels' => $labels,
                'datasets' => [
                    [
                        'label' => 'Текст',
                        'data' => $textData,
                        'color' => '#10B981',
                    ],
                    [
                        'label' => 'Голос',
                        'data' => $voiceData,
                        'color' => '#3B82F6',
                    ],
                    [
                        'label' => 'RAG',
                        'data' => $ragData,
                        'color' => '#A855F7',
                    ],
                ],
            ],
        ]);
    }

    /**
     * Получить данные для графика AI ресурсов (токены из AiUsageEvent)
     */
    public function resourcesChart(Request $request): JsonResponse
    {
        $period = (int) $request->query('period', 7);
        $tenantId = $request->query('tenant_id');

        $startDate = Carbon::now()->subDays($period - 1)->startOfDay();

        // Получаем токены за период одним запросом
        $rows = AiUsageEvent::query()
            ->selectRaw('DATE(occurred_at) as date, COALESCE(SUM(total_tokens), 0) as tokens')
            ->when($tenantId, fn($q) => $q->where('tenant_id', $tenantId))
            ->where('occurred_at', '>=', $startDate)
            ->groupBy('date')
            ->orderBy('date')
            ->get();

        // Генерируем даты
        $dates = collect();
        for ($i = 0; $i < $period; $i++) {
            $dates->push($startDate->copy()->addDays($i)->format('Y-m-d'));
        }

        $tokensData = [];
        foreach ($dates as $date) {
            $tokensData[] = (int) ($rows->firstWhere('date', $date)?->tokens ?? 0);
        }

        $labels = $dates->map(fn($date) => Carbon::parse($date)->format('d.m'))->toArray();

        return response()->json([
            'success' => true,
            'data' => [
                'labels' => $labels,
                'datasets' => [
                    [
                        'label' => 'Токены',
                        'data' => $tokensData,
                        'color' => '#FB923C',
                    ],
                ],
            ],
        ]);
    }
}
