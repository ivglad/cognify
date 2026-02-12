import { Pencil, Check, X, AlertTriangle } from 'lucide-react';
import { DataTable, type Column } from '@/components/shared';
import { useAppSelector } from '@/app/store';
import { selectIsSuperAdmin } from '@/features/auth';
import type { ViewMode } from '@/hooks';
import type { TelegramBot } from '../types';

interface TelegramBotsTableProps {
  data: TelegramBot[];
  isLoading?: boolean;
  onEdit?: (bot: TelegramBot) => void;
  viewMode?: ViewMode;
}

export function TelegramBotsTable({
  data,
  isLoading,
  onEdit,
  viewMode,
}: TelegramBotsTableProps) {
  const isSuperAdmin = useAppSelector(selectIsSuperAdmin);

  const columns: Column<TelegramBot>[] = [
    // Организация (только для Super Admin)
    ...(isSuperAdmin
      ? [
          {
            key: 'tenant' as const,
            header: 'Организация',
            render: (bot: TelegramBot) => (
              <span className="text-slate-300">{bot.tenant?.name ?? '—'}</span>
            ),
          },
        ]
      : []),
    {
      key: 'bot_username',
      header: 'Username',
      mobileTitle: true,
      render: (bot) => (
        <span className="font-medium text-white">
          {bot.bot_username ? `@${bot.bot_username}` : <span className="text-slate-500">Не настроен</span>}
        </span>
      ),
    },
    {
      key: 'is_configured',
      header: 'Токен',
      className: 'text-center',
      render: (bot) =>
        bot.is_configured ? (
          <div className="flex items-center gap-1.5">
            <div className="w-6 h-6 rounded-full bg-green-500/20 flex items-center justify-center shrink-0">
              <Check className="w-3.5 h-3.5 text-green-400" />
            </div>
            <span className="text-xs text-green-400">Токен</span>
          </div>
        ) : (
          <div className="flex items-center gap-1.5">
            <div className="w-6 h-6 rounded-full bg-slate-500/20 flex items-center justify-center shrink-0">
              <X className="w-3.5 h-3.5 text-slate-400" />
            </div>
            <span className="text-xs text-slate-500">Токен</span>
          </div>
        ),
    },
    {
      key: 'is_active',
      header: 'Активен',
      className: 'text-center',
      render: (bot) =>
        bot.is_active ? (
          <div className="flex items-center gap-1.5">
            <div className="w-6 h-6 rounded-full bg-green-500/20 flex items-center justify-center shrink-0">
              <Check className="w-3.5 h-3.5 text-green-400" />
            </div>
            <span className="text-xs text-green-400">Активен</span>
          </div>
        ) : (
          <div className="flex items-center gap-1.5">
            <div className="w-6 h-6 rounded-full bg-slate-500/20 flex items-center justify-center shrink-0">
              <X className="w-3.5 h-3.5 text-slate-400" />
            </div>
            <span className="text-xs text-slate-500">Неактивен</span>
          </div>
        ),
    },
    {
      key: 'last_error_at',
      header: 'Ошибка',
      hideOnMobile: true,
      render: (bot) =>
        bot.last_error_at ? (
          <div className="flex items-center gap-2 text-red-400">
            <AlertTriangle className="w-4 h-4" />
            <span className="text-sm">
              {new Date(bot.last_error_at).toLocaleDateString('ru-RU')}
            </span>
          </div>
        ) : (
          <span className="text-slate-500">—</span>
        ),
    },
    {
      key: 'updated_at',
      header: 'Обновлён',
      hideOnMobile: true,
      render: (bot) => (
        <span className="text-slate-400 text-sm">
          {new Date(bot.updated_at).toLocaleDateString('ru-RU')}
        </span>
      ),
    },
    {
      key: 'actions',
      header: '',
      className: 'w-16',
      hideOnMobile: true,
      render: (bot) => (
        <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
          <button
            onClick={(e) => {
              e.stopPropagation();
              onEdit?.(bot);
            }}
            className="p-2 rounded-lg hover:bg-white/10 text-slate-400 hover:text-white transition-colors"
          >
            <Pencil className="w-4 h-4" />
          </button>
        </div>
      ),
    },
  ];

  return (
    <DataTable
      data={data}
      columns={columns}
      isLoading={isLoading}
      emptyMessage="Telegram боты не найдены"
      onRowClick={onEdit}
      viewMode={viewMode}
    />
  );
}
