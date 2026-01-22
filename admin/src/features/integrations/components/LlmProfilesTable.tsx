import { useState } from 'react';
import { Pencil, Trash2, Check, X } from 'lucide-react';
import { DataTable, type Column, StatusBadge } from '@/components/shared';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import type { ViewMode } from '@/hooks';
import type { LlmRoutingProfile } from '../types';

// Компонент для редактирования приоритета через Popover
function PriorityEditor({
  profile,
  onPriorityChange,
}: {
  profile: LlmRoutingProfile;
  onPriorityChange?: (profile: LlmRoutingProfile, priority: number) => void;
}) {
  const [open, setOpen] = useState(false);
  const [value, setValue] = useState(profile.priority.toString());

  const handleSave = () => {
    const newPriority = parseInt(value) || 0;
    onPriorityChange?.(profile, newPriority);
    setOpen(false);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      handleSave();
    }
    if (e.key === 'Escape') {
      setValue(profile.priority.toString());
      setOpen(false);
    }
  };

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <button
          onClick={(e) => e.stopPropagation()}
          className="px-3 py-1.5 rounded-lg glass-input border-white/10 text-white text-sm hover:bg-white/10 transition-colors min-w-[3rem] text-center"
        >
          {profile.priority}
        </button>
      </PopoverTrigger>
      <PopoverContent
        className="w-56 p-3 glass-panel border-white/10"
        align="end"
        side="bottom"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="space-y-3">
          <div className="text-sm text-slate-400">Приоритет</div>
          <Input
            type="number"
            min={0}
            value={value}
            onChange={(e) => setValue(e.target.value)}
            onKeyDown={handleKeyDown}
            className="h-9 glass-input border-white/10 text-white text-center"
            autoFocus
          />
          <div className="flex gap-2">
            <Button
              size="sm"
              variant="ghost"
              onClick={() => {
                setValue(profile.priority.toString());
                setOpen(false);
              }}
              className="flex-1 text-slate-400 hover:text-white text-xs"
            >
              Отмена
            </Button>
            <Button
              size="sm"
              onClick={handleSave}
              className="flex-1 bg-primary-500 hover:bg-primary-600 text-white text-xs"
            >
              Сохранить
            </Button>
          </div>
        </div>
      </PopoverContent>
    </Popover>
  );
}

interface LlmProfilesTableProps {
  data: LlmRoutingProfile[];
  isLoading?: boolean;
  sort?: string;
  onSortChange?: (sort: string) => void;
  onEdit?: (profile: LlmRoutingProfile) => void;
  onDelete?: (profile: LlmRoutingProfile) => void;
  onPriorityChange?: (profile: LlmRoutingProfile, priority: number) => void;
  viewMode?: ViewMode;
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
  viewMode,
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
        <PriorityEditor profile={profile} onPriorityChange={onPriorityChange} />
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
      viewMode={viewMode}
    />
  );
}
