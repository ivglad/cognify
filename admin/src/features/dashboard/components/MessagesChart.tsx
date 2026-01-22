import { useState, useMemo } from 'react';
import { Area, AreaChart, CartesianGrid, XAxis } from 'recharts';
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
  ChartLegend,
  ChartLegendContent,
  ChartTooltip,
  ChartTooltipContent,
} from '@/components/ui/chart';
import type { ChartData, ChartPeriod } from '../types';

interface MessagesChartProps {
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
  text: {
    label: 'Текст',
    color: '#22c55e', // green-500
  },
  voice: {
    label: 'Голос',
    color: '#3b82f6', // blue-500
  },
  rag: {
    label: 'RAG',
    color: '#f59e0b', // amber-500
  },
} satisfies ChartConfig;

export function MessagesChart({ data, isLoading, period, onPeriodChange }: MessagesChartProps) {
  const [activeChart, setActiveChart] = useState<keyof typeof chartConfig | 'all'>('all');

  // Преобразование данных API в формат Recharts
  const chartData = useMemo(() => {
    if (!data?.labels || !data?.datasets) return [];

    return data.labels.map((label, index) => {
      const point: Record<string, string | number> = { date: label };
      data.datasets.forEach((dataset) => {
        // Маппинг label -> key
        const key = dataset.label.toLowerCase() === 'текст' ? 'text' 
          : dataset.label.toLowerCase() === 'голос' ? 'voice' 
          : 'rag';
        point[key] = dataset.data[index] ?? 0;
      });
      return point;
    });
  }, [data]);

  // Подсчёт totals для каждого типа
  const totals = useMemo(() => {
    return {
      text: chartData.reduce((acc, curr) => acc + (Number(curr.text) || 0), 0),
      voice: chartData.reduce((acc, curr) => acc + (Number(curr.voice) || 0), 0),
      rag: chartData.reduce((acc, curr) => acc + (Number(curr.rag) || 0), 0),
    };
  }, [chartData]);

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
          <CardTitle className="text-white">Сообщения</CardTitle>
          <CardDescription className="text-slate-400">
            Динамика сообщений по типам
          </CardDescription>
        </div>
        <div className="flex flex-wrap border-t border-white/5 sm:border-t-0">
          {(['text', 'voice', 'rag'] as const).map((key, index) => (
            <button
              key={key}
              data-active={activeChart === key}
              className={`relative z-30 flex flex-1 min-w-[100px] flex-col justify-center gap-1 px-4 py-3 text-left transition-colors hover:bg-white/5 data-[active=true]:bg-white/10 ${
                index > 0 ? 'border-l border-white/5' : ''
              } ${index === 0 ? 'border-t border-white/5 sm:border-t-0' : ''}`}
              onClick={() => setActiveChart(activeChart === key ? 'all' : key)}
            >
              <span className="text-xs text-slate-400 truncate">
                {chartConfig[key].label}
              </span>
              <span className="text-base font-bold leading-none text-white sm:text-lg">
                {totals[key].toLocaleString('ru-RU')}
              </span>
            </button>
          ))}
        </div>
      </CardHeader>
      <CardContent className="px-2 pt-4 sm:px-6 sm:pt-6">
        {/* Переключатель периода */}
        <div className="flex flex-wrap gap-2 mb-4">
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

        <ChartContainer config={chartConfig} className="aspect-auto h-[250px] w-full">
          <AreaChart data={chartData}>
            <defs>
              <linearGradient id="fillText" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="var(--color-text)" stopOpacity={0.8} />
                <stop offset="95%" stopColor="var(--color-text)" stopOpacity={0.1} />
              </linearGradient>
              <linearGradient id="fillVoice" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="var(--color-voice)" stopOpacity={0.8} />
                <stop offset="95%" stopColor="var(--color-voice)" stopOpacity={0.1} />
              </linearGradient>
              <linearGradient id="fillRag" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="var(--color-rag)" stopOpacity={0.8} />
                <stop offset="95%" stopColor="var(--color-rag)" stopOpacity={0.1} />
              </linearGradient>
            </defs>
            <CartesianGrid vertical={false} stroke="rgba(255,255,255,0.05)" />
            <XAxis
              dataKey="date"
              tickLine={false}
              axisLine={false}
              tickMargin={8}
              minTickGap={32}
              tick={{ fill: '#64748b', fontSize: 12 }}
            />
            <ChartTooltip
              cursor={false}
              content={
                <ChartTooltipContent
                  labelFormatter={(value) => value}
                  indicator="dot"
                />
              }
            />
            {(activeChart === 'all' || activeChart === 'text') && (
              <Area
                dataKey="text"
                type="natural"
                fill="url(#fillText)"
                stroke="var(--color-text)"
                stackId="a"
              />
            )}
            {(activeChart === 'all' || activeChart === 'voice') && (
              <Area
                dataKey="voice"
                type="natural"
                fill="url(#fillVoice)"
                stroke="var(--color-voice)"
                stackId="a"
              />
            )}
            {(activeChart === 'all' || activeChart === 'rag') && (
              <Area
                dataKey="rag"
                type="natural"
                fill="url(#fillRag)"
                stroke="var(--color-rag)"
                stackId="a"
              />
            )}
            <ChartLegend content={<ChartLegendContent />} />
          </AreaChart>
        </ChartContainer>
      </CardContent>
    </Card>
  );
}
