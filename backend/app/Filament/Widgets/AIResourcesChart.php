<?php

namespace App\Filament\Widgets;

use App\Models\AiUsageEvent;
use Filament\Widgets\ChartWidget;
use Illuminate\Support\Carbon;

class AIResourcesChart extends ChartWidget
{
    protected ?string $heading = 'Потребление AI ресурсов';

    protected static ?int $sort = 1;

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

        $dates = collect();
        for ($i = 0; $i < $days; $i++) {
            $dates->push($startDate->copy()->addDays($i)->format('Y-m-d'));
        }

        $rows = AiUsageEvent::query()
            ->selectRaw('DATE(occurred_at) as date, COALESCE(SUM(total_tokens), 0) as tokens, COALESCE(SUM(requests_count), 0) as requests')
            ->where('occurred_at', '>=', $startDate)
            ->groupBy('date')
            ->orderBy('date')
            ->get();

        $tokensData = [];
        foreach ($dates as $date) {
            $tokensData[] = (int) ($rows->firstWhere('date', $date)?->tokens ?? 0);
        }

        $labels = $dates->map(fn ($date) => Carbon::parse($date)->format('d.m'))->toArray();

        return [
            'datasets' => [
                [
                    'label' => 'Токены',
                    'data' => $tokensData,
                    'backgroundColor' => 'rgba(251, 146, 60, 0.2)',
                    'borderColor' => 'rgb(251, 146, 60)',
                    'borderWidth' => 2,
                    'yAxisID' => 'y',
                ],
            ],
            'labels' => $labels,
        ];
    }

    protected function getOptions(): array
    {
        return [
            'scales' => [
                'y' => [
                    'type' => 'linear',
                    'display' => true,
                    'position' => 'left',
                    'beginAtZero' => true,
                    'min' => 0,
                    'ticks' => [
                        'precision' => 0,
                    ],
                    'title' => [
                        'display' => true,
                        'text' => 'Токены',
                    ],
                ],
            ],
            'datasets' => [
                'barPercentage' => 0.9,
                'categoryPercentage' => 0.8,
            ],
        ];
    }

    protected function getType(): string
    {
        return 'bar';
    }
}
