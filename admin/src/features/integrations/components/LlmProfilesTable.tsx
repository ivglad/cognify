import { Pencil, Trash2, Check, X } from 'lucide-react';
import { DataTable, type Column, StatusBadge } from '@/components/shared';
import { Input } from '@/components/ui/input';
import type { LlmRoutingProfile } from '../types';

interface LlmProfilesTableProps {
  data: LlmRoutingProfile[];
  isLoading?: boolean;
  sort?: string;
  onSortChange?: (sort: string) => void;
  onEdit?: (profile: LlmRoutingProfile) => void;
  onDelete?: (profile: LlmRoutingProfile) => void;
  onPriorityChange?: (profile: LlmRoutingProfile, priority: number) => void;
}

// Форматирование больших чисел
function formatNumber(num: number): string {
  if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`;
  if (num >= 1000) return `${(num / 1000).toFixed(1)}K`;
  return num.toString();
}

// Цвета статусов
const statusConfig: Record<string, { label: string; variant: 'success' | 'error' | 'default' }> = {
  available: { label: 'Доступна', variant: 'success' },
  unavailable: { label: 'Недоступна', variant: 'error' },
  unknown: { label: 'Неизвестно', variant: 'default' },
};

export function LlmProfilesTable({
  data,
  isLoading,
  sort,
  onSortChange,
  onEdit,
  onDelete,
  onPriorityChange,
}: LlmProfilesTableProps) {
  const columns: Column<LlmRoutingProfile>[] = [
    {
      key: 'model_name',
      header: 'Модель',
      sortable: true,
      mobileTitle: true,
      render: (profile) => (
        <div>
          <span className="font-medium text-white">{profile.model_name}</span>
          {profile.is_system && (
            <span className="ml-2 text-xs px-1.5 py-0.5 rounded bg-primary-500/20 text-primary-400">
              system
            </span>
          )}
        </div>
      ),
    },
    {
      key: 'provider',
      header: 'Провайдер',
      render: (profile) => (
        <span className="text-slate-300 capitalize">
          {profile.proxy_model?.metadata?.owned_by ?? profile.provider}
        </span>
      ),
    },
    {
      key: 'status',
      header: 'Статус',
      render: (profile) => {
        const status = profile.proxy_model?.status ?? 'unknown';
        const config = statusConfig[status];
        return <StatusBadge label={config.label} variant={config.variant} />;
      },
    },
    {
      key: 'priority',
      header: 'Приоритет',
      sortable: true,
      className: 'w-24',
      render: (profile) => (
        <Input
          type="number"
          min={0}
          value={profile.priority}
          onChange={(e) => onPriorityChange?.(profile, parseInt(e.target.value) || 0)}
          onClick={(e) => e.stopPropagation()}
          className="w-16 h-8 text-center glass-input border-white/10 text-white text-sm"
        />
      ),
    },
    {
      key: 'is_enabled',
      header: 'Активна',
      className: 'text-center',
      render: (profile) =>
        profile.is_enabled ? (
          <div className="flex items-center justify-center">
            <div className="w-6 h-6 rounded-full bg-green-500/20 flex items-center justify-center">
              <Check className="w-3.5 h-3.5 text-green-400" />
            </div>
          </div>
        ) : (
          <div className="flex items-center justify-center">
            <div className="w-6 h-6 rounded-full bg-slate-500/20 flex items-center justify-center">
              <X className="w-3.5 h-3.5 text-slate-400" />
            </div>
          </div>
        ),
    },
    {
      key: 'requests_count',
      header: 'Запросов',
      hideOnMobile: true,
      render: (profile) => (
        <span className="text-slate-300">{formatNumber(profile.requests_count)}</span>
      ),
    },
    {
      key: 'tokens_count',
      header: 'Токенов',
      hideOnMobile: true,
      render: (profile) => (
        <span className="text-slate-300">{formatNumber(profile.tokens_count)}</span>
      ),
    },
    {
      key: 'last_seen_at',
      header: 'Синхронизация',
      hideOnMobile: true,
      render: (profile) =>
        profile.proxy_model?.last_seen_at ? (
          <span className="text-slate-400 text-sm">
            {new Date(profile.proxy_model.last_seen_at).toLocaleDateString('ru-RU')}
          </span>
        ) : (
          <span className="text-slate-500">—</span>
        ),
    },
    {
      key: 'actions',
      header: '',
      className: 'w-24',
      hideOnMobile: true,
      render: (profile) => (
        <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
          <button
            onClick={(e) => {
              e.stopPropagation();
              onEdit?.(profile);
            }}
            className="p-2 rounded-lg hover:bg-white/10 text-slate-400 hover:text-white transition-colors"
          >
            <Pencil className="w-4 h-4" />
          </button>
          {!profile.is_system && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                onDelete?.(profile);
              }}
              className="p-2 rounded-lg hover:bg-red-500/20 text-slate-400 hover:text-red-400 transition-colors"
            >
              <Trash2 className="w-4 h-4" />
            </button>
          )}
        </div>
      ),
    },
  ];

  return (
    <DataTable
      data={data}
      columns={columns}
      sort={sort}
      onSortChange={onSortChange}
      isLoading={isLoading}
      emptyMessage="LLM модели не найдены"
      onRowClick={onEdit}
    />
  );
}
