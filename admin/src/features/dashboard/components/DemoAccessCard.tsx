import { AlertTriangle, Clock3 } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import type { DemoAccessState } from '../types';

interface DemoAccessCardProps {
  demoAccess: DemoAccessState;
}

const LIMIT_KEYS = [
  'max_users',
  'max_documents',
  'max_storage_mb',
  'max_requests_per_day',
  'max_tokens_per_day',
  'max_stt_seconds_per_day',
] as const;

type LimitKey = (typeof LIMIT_KEYS)[number];

const LIMIT_META: Record<LimitKey, { label: string; unit: string }> = {
  max_users: { label: 'Пользователи', unit: '' },
  max_documents: { label: 'Документы', unit: '' },
  max_storage_mb: { label: 'Хранилище', unit: 'МБ' },
  max_requests_per_day: { label: 'Запросы в день', unit: '' },
  max_tokens_per_day: { label: 'Токены в день', unit: '' },
  max_stt_seconds_per_day: { label: 'STT секунд в день', unit: 'сек' },
};

const statusLabelMap: Record<DemoAccessState['access_status'], string> = {
  active: 'Активен',
  expired: 'Истек',
  blocked: 'Заблокирован',
};

const statusClassMap: Record<DemoAccessState['access_status'], string> = {
  active: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
  expired: 'bg-red-500/10 text-red-400 border-red-500/30',
  blocked: 'bg-amber-500/10 text-amber-400 border-amber-500/30',
};

function formatValue(value: number, unit: string): string {
  const formatted = value.toLocaleString('ru-RU');
  return unit ? `${formatted} ${unit}` : formatted;
}

function formatRemainingTime(seconds: number | null): string {
  if (seconds === null) {
    return '—';
  }

  if (seconds <= 0) {
    return 'Истек';
  }

  const days = Math.floor(seconds / 86400);
  const hours = Math.floor((seconds % 86400) / 3600);

  if (days > 0) {
    return `${days} дн. ${hours} ч.`;
  }

  const minutes = Math.floor((seconds % 3600) / 60);
  return `${hours} ч. ${minutes} мин.`;
}

export function DemoAccessCard({ demoAccess }: DemoAccessCardProps) {
  return (
    <Card className="glass-input border-white/10">
      <CardHeader className="pb-3">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <CardTitle className="text-white">Лимиты demo-доступа</CardTitle>
            <CardDescription className="mt-1 text-slate-400">
              Использование и остатки
            </CardDescription>
          </div>
          <span className={`inline-flex w-fit items-center rounded-full border px-2.5 py-1 text-xs font-medium ${statusClassMap[demoAccess.access_status]}`}>
            {statusLabelMap[demoAccess.access_status]}
          </span>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="grid grid-cols-1 gap-2 text-sm text-slate-300 sm:grid-cols-3">
          <div className="flex items-center justify-between gap-2 rounded-lg border border-white/5 bg-white/2 px-3 py-2.5">
            <span className="text-slate-500">Доступ до</span>
            <span>{demoAccess.expires_at ? new Date(demoAccess.expires_at).toLocaleString('ru-RU') : '—'}</span>
          </div>
          <div className="flex items-center justify-between gap-2 rounded-lg border border-white/5 bg-white/2 px-3 py-2.5">
            <span className="text-slate-500">Осталось</span>
            <span className="inline-flex items-center gap-1.5">
              <Clock3 className="h-4 w-4 text-slate-400" />
              {formatRemainingTime(demoAccess.remaining_seconds)}
            </span>
          </div>
          <div className="flex items-center justify-between gap-2 rounded-lg border border-white/5 bg-white/2 px-3 py-2.5">
            <span className="text-slate-500">Файл</span>
            <span>{formatValue(demoAccess.limits.max_document_size_mb ?? 0, 'МБ')}</span>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-2 md:grid-cols-2 xl:grid-cols-3">
          {LIMIT_KEYS.map((key) => {
            const meta = LIMIT_META[key];
            const limit = Number(demoAccess.limits[key] ?? 0);
            const used = Number(demoAccess.usage[key] ?? 0);
            const isUnlimited = limit <= 0;
            const percent = isUnlimited ? 0 : Math.min(100, Math.round((used / limit) * 100));
            const isLow = demoAccess.low_limits.includes(key);

            return (
              <div key={key} className="rounded-lg border border-white/5 bg-white/2 px-3 py-2.5">
                <div className="mb-1.5 flex items-center justify-between gap-2">
                  <p className="text-sm text-slate-300">{meta.label}</p>
                  <div className="flex items-center gap-2 text-xs">
                    {isLow && !isUnlimited && (
                      <span className="inline-flex items-center rounded-full border border-amber-500/30 bg-amber-500/10 p-1 text-amber-300">
                        <AlertTriangle className="h-3 w-3" />
                      </span>
                    )}
                    <span className="text-slate-400 whitespace-nowrap">
                      {formatValue(used, meta.unit)} / {isUnlimited ? 'Без лимита' : formatValue(limit, meta.unit)}
                    </span>
                  </div>
                </div>

                {!isUnlimited && (
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-white/10">
                    <div
                      className={`h-full rounded-full ${isLow ? 'bg-amber-400' : 'bg-primary-500'}`}
                      style={{ width: `${percent}%` }}
                    />
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}
