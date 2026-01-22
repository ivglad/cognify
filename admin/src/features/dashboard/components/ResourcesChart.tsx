import { useMemo } from 'react';
import { Area, AreaChart, CartesianGrid, XAxis, YAxis } from 'recharts';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import {
  type ChartConfig,
  ChartContainer,
  ChartTooltip,
  ChartTooltipContent,
} from '@/components/ui/chart';
import type { ChartData, ChartPeriod } from '../types';

interface ResourcesChartProps {
  data?: ChartData;
  isLoading?: boolean;
  period: ChartPeriod;
  onPeriodChange: (period: ChartPeriod) => void;
}

const periodLabels: Record<ChartPeriod, string> = {
  '7': '7 дней',
  '14': '14 дней',
  '30': '30 дней',
};

const chartConfig = {
  tokens: {
    label: 'Токены',
    color: '#229ED9', // primary-500
  },
} satisfies ChartConfig;

export function ResourcesChart({ data, isLoading, period, onPeriodChange }: ResourcesChartProps) {
  // Преобразование данных API в формат Recharts
  const chartData = useMemo(() => {
    if (!data?.labels || !data?.datasets) return [];

    return data.labels.map((label, index) => {
      const point: Record<string, string | number> = { date: label };
      data.datasets.forEach((dataset) => {
        point.tokens = dataset.data[index] ?? 0;
      });
      return point;
    });
  }, [data]);

  // Подсчёт total
  const total = useMemo(() => {
    return chartData.reduce((acc, curr) => acc + (Number(curr.tokens) || 0), 0);
  }, [chartData]);

  // Форматирование больших чисел
  const formatNumber = (num: number) => {
    if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`;
    if (num >= 1000) return `${(num / 1000).toFixed(1)}K`;
    return num.toString();
  };

  if (isLoading) {
    return (
      <Card className="glass-input border-white/10">
        <CardHeader className="p-6">
          <div className="h-6 w-48 bg-white/5 rounded animate-pulse" />
        </CardHeader>
        <CardContent className="p-6 pt-0">
          <div className="h-[250px] bg-white/5 rounded animate-pulse" />
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="glass-input border-white/10">
      <CardHeader className="flex flex-col items-stretch space-y-0 border-b border-white/5 p-0">
        <div className="flex flex-1 flex-col justify-center gap-1 px-4 py-4 sm:px-6 sm:py-5">
          <CardTitle className="text-white">AI Ресурсы</CardTitle>
          <CardDescription className="text-slate-400">
            Потребление токенов LLM
          </CardDescription>
        </div>
        <div className="flex border-t border-white/5 sm:border-t-0 sm:border-l">
          <div className="flex flex-1 flex-col justify-center gap-1 px-4 py-3 sm:px-6 sm:py-4 bg-white/5">
            <span className="text-xs text-slate-400">Всего токенов</span>
            <span className="text-base font-bold leading-none text-white sm:text-lg">
              {formatNumber(total)}
            </span>
          </div>
        </div>
      </CardHeader>
      <CardContent className="px-2 pt-3 sm:px-4 sm:pt-4">
        {/* Переключатель периода */}
        <div className="flex flex-wrap gap-2 mb-3">
          {(['7', '14', '30'] as ChartPeriod[]).map((p) => (
            <button
              key={p}
              onClick={() => onPeriodChange(p)}
              className={`px-3 py-1 rounded-full text-xs font-medium transition-colors ${
                period === p
                  ? 'bg-primary-500/20 text-primary-400 border border-primary-500/30'
                  : 'text-slate-400 hover:bg-white/10'
              }`}
            >
              {periodLabels[p]}
            </button>
          ))}
        </div>

        <ChartContainer config={chartConfig} className="aspect-auto h-[200px] w-full">
          <AreaChart data={chartData}>
            <defs>
              <linearGradient id="fillTokens" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="var(--color-tokens)" stopOpacity={0.8} />
                <stop offset="95%" stopColor="var(--color-tokens)" stopOpacity={0.1} />
              </linearGradient>
            </defs>
            <CartesianGrid vertical={false} stroke="rgba(255,255,255,0.05)" />
            <XAxis
              dataKey="date"
              tickLine={false}
              axisLine={false}
              tickMargin={8}
              minTickGap={32}
              tick={{ fill: '#64748b', fontSize: 11 }}
            />
            <YAxis
              tickLine={false}
              axisLine={false}
              tickMargin={8}
              tick={{ fill: '#64748b', fontSize: 11 }}
              tickFormatter={formatNumber}
            />
            <ChartTooltip
              cursor={false}
              content={
                <ChartTooltipContent
                  labelFormatter={(value) => value}
                  indicator="line"
                />
              }
            />
            <Area
              dataKey="tokens"
              type="natural"
              fill="url(#fillTokens)"
              stroke="var(--color-tokens)"
              strokeWidth={2}
            />
          </AreaChart>
        </ChartContainer>
      </CardContent>
    </Card>
  );
}
