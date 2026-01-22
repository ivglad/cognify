import { MessageSquare } from 'lucide-react';
import { DataTable, type Column } from '@/components/shared';
import { Checkbox } from '@/components/ui/checkbox';
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import type { ViewMode } from '@/hooks';
import type { Chat } from '../types';

interface ChatsTableProps {
  data: Omit<Chat, 'messages'>[];
  isLoading?: boolean;
  sort?: string;
  onSortChange?: (sort: string) => void;
  onRowClick?: (chat: Omit<Chat, 'messages'>) => void;
  selectedIds?: string[];
  onSelectionChange?: (ids: string[]) => void;
  viewMode?: ViewMode;
}

export function ChatsTable({
  data,
  isLoading,
  sort,
  onSortChange,
  onRowClick,
  selectedIds = [],
  onSelectionChange,
  viewMode,
}: ChatsTableProps) {
  const allSelected = data.length > 0 && selectedIds.length === data.length;
  const someSelected = selectedIds.length > 0 && selectedIds.length < data.length;

  const handleSelectAll = (checked: boolean) => {
    if (checked) {
      onSelectionChange?.(data.map((chat) => chat.id));
    } else {
      onSelectionChange?.([]);
    }
  };

  const handleSelectOne = (id: string, checked: boolean) => {
    if (checked) {
      onSelectionChange?.([...selectedIds, id]);
    } else {
      onSelectionChange?.(selectedIds.filter((selectedId) => selectedId !== id));
    }
  };

  const columns: Column<Omit<Chat, 'messages'>>[] = [
    {
      key: 'checkbox',
      header: (
        <Checkbox
          checked={allSelected}
          ref={(el) => {
            if (el) {
              (el as HTMLButtonElement).dataset.state = someSelected ? 'indeterminate' : allSelected ? 'checked' : 'unchecked';
            }
          }}
          onCheckedChange={(checked) => handleSelectAll(!!checked)}
          onClick={(e) => e.stopPropagation()}
          className="border-white/20 data-[state=checked]:bg-primary-500 data-[state=checked]:border-primary-500"
        />
      ),
      className: 'w-12',
      headerClassName: 'w-12',
      hideOnMobile: true,
      render: (chat) => (
        <Checkbox
          checked={selectedIds.includes(chat.id)}
          onCheckedChange={(checked) => handleSelectOne(chat.id, !!checked)}
          onClick={(e) => e.stopPropagation()}
          className="border-white/20 data-[state=checked]:bg-primary-500 data-[state=checked]:border-primary-500"
        />
      ),
    },
    {
      key: 'user.name',
      header: 'Пользователь',
      sortable: false,
      mobileTitle: true,
      render: (chat) => (
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-full bg-gradient-to-br from-primary-500 to-purple-600 flex items-center justify-center text-white font-bold text-sm flex-shrink-0">
            {chat.user.name.charAt(0)}
          </div>
          <div className="min-w-0">
            <span className="font-medium text-white block truncate">{chat.user.name}</span>
            {chat.user.tenant && (
              <span className="text-xs text-slate-500">{chat.user.tenant.name}</span>
            )}
          </div>
        </div>
      ),
    },
    {
      key: 'title',
      header: 'Тема',
      mobileSubtitle: true,
      render: (chat) => (
        <Tooltip>
          <TooltipTrigger asChild>
            <span className="text-slate-300 truncate block max-w-[300px] cursor-help">
              {chat.title}
            </span>
          </TooltipTrigger>
          <TooltipContent side="top" className="max-w-md">
            {chat.title}
          </TooltipContent>
        </Tooltip>
      ),
    },
    {
      key: 'messages_count',
      header: 'Сообщений',
      className: 'w-32 text-center',
      hideOnMobile: true,
      render: (chat) => (
        <div className="flex items-center justify-center gap-2 text-slate-400">
          <MessageSquare className="w-4 h-4" />
          <span>{chat.messages_count}</span>
        </div>
      ),
    },
    {
      key: 'last_message_at',
      header: 'Последняя активность',
      sortable: true,
      hideOnMobile: true,
      render: (chat) => (
        <span className="text-slate-400 text-sm">
          {new Date(chat.last_message_at).toLocaleString('ru-RU', {
            day: '2-digit',
            month: '2-digit',
            year: 'numeric',
            hour: '2-digit',
            minute: '2-digit',
          })}
        </span>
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
      emptyMessage="Чаты не найдены"
      onRowClick={onRowClick}
      getRowKey={(chat) => chat.id}
      viewMode={viewMode}
    />
  );
}
