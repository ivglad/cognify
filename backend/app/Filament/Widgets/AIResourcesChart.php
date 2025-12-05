<?php

namespace App\Filament\Widgets;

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

        // TODO: Заменить на реальные данные из логов/метрик AI
        // Пока генерируем заглушку
        $tokensData = [];
        $requestsData = [];

        foreach ($dates as $date) {
            // Заглушка: случайные данные для демонстрации
            $tokensData[] = rand(1000, 50000);
            $requestsData[] = rand(10, 200);
        }

        $labels = $dates->map(fn ($date) => Carbon::parse($date)->format('d.m'))->toArray();

        return [
            'datasets' => [
                [
                    'label' => 'Токены (тыс.)',
                    'data' => array_map(fn ($v) => round($v / 1000, 1), $tokensData),
                    'backgroundColor' => 'rgba(251, 146, 60, 0.2)',
                    'borderColor' => 'rgb(251, 146, 60)',
                    'borderWidth' => 2,
                    'yAxisID' => 'y',
                ],
                [
                    'label' => 'Запросы',
                    'data' => $requestsData,
                    'backgroundColor' => 'rgba(34, 197, 94, 0.2)',
                    'borderColor' => 'rgb(34, 197, 94)',
                    'borderWidth' => 2,
                    'yAxisID' => 'y1',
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
                    'title' => [
                        'display' => true,
                        'text' => 'Токены (тыс.)',
                    ],
                ],
                'y1' => [
                    'type' => 'linear',
                    'display' => true,
                    'position' => 'right',
                    'title' => [
                        'display' => true,
                        'text' => 'Запросы',
                    ],
                    'grid' => [
                        'drawOnChartArea' => false,
                    ],
                ],
            ],
        ];
    }

    protected function getType(): string
    {
        return 'line';
    }
}
