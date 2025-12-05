<?php

namespace App\Filament\Widgets;

use App\Models\ChatHistory;
use Filament\Widgets\ChartWidget;
use Illuminate\Support\Carbon;

class MessagesChart extends ChartWidget
{
    protected ?string $heading = 'Сообщения по дням';

    protected static ?int $sort = 2;

    protected int|string|array $columnSpan = 'full';

    protected ?string $maxHeight = '300px';

    public ?string $filter = '7';

    protected function getFilters(): ?array
    {
        return [
            '7' => 'Последние 7 дней',
            '14' => 'Последние 14 дней',
            '30' => 'Последние 30 дней',
        ];
    }

    protected function getData(): array
    {
        $days = (int) $this->filter;
        $startDate = Carbon::now()->subDays($days - 1)->startOfDay();

        $messages = ChatHistory::selectRaw('DATE(created_at) as date, message_type, COUNT(*) as count')
            ->where('created_at', '>=', $startDate)
            ->groupBy('date', 'message_type')
            ->orderBy('date')
            ->get();

        $dates = collect();
        for ($i = 0; $i < $days; $i++) {
            $dates->push($startDate->copy()->addDays($i)->format('Y-m-d'));
        }

        $textData = [];
        $voiceData = [];
        $ragData = [];

        foreach ($dates as $date) {
            $textData[] = $messages->where('date', $date)->where('message_type', 'text')->first()?->count ?? 0;
            $voiceData[] = $messages->where('date', $date)->where('message_type', 'voice')->first()?->count ?? 0;
            $ragData[] = $messages->where('date', $date)->where('message_type', 'rag')->first()?->count ?? 0;
        }

        $labels = $dates->map(fn ($date) => Carbon::parse($date)->format('d.m'))->toArray();

        return [
            'datasets' => [
                [
                    'label' => 'Текст',
                    'data' => $textData,
                    'backgroundColor' => 'rgba(16, 185, 129, 0.2)',
                    'borderColor' => 'rgb(16, 185, 129)',
                    'borderWidth' => 2,
                ],
                [
                    'label' => 'Голос',
                    'data' => $voiceData,
                    'backgroundColor' => 'rgba(59, 130, 246, 0.2)',
                    'borderColor' => 'rgb(59, 130, 246)',
                    'borderWidth' => 2,
                ],
                [
                    'label' => 'RAG',
                    'data' => $ragData,
                    'backgroundColor' => 'rgba(168, 85, 247, 0.2)',
                    'borderColor' => 'rgb(168, 85, 247)',
                    'borderWidth' => 2,
                ],
            ],
            'labels' => $labels,
        ];
    }

    protected function getType(): string
    {
        return 'bar';
    }
}
