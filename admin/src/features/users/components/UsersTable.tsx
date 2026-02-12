import { Trash2, MoreVertical, Check, X } from 'lucide-react';
import { DataTable, type Column, StatusBadge } from '@/components/shared';
import { Checkbox } from '@/components/ui/checkbox';
import { Badge } from '@/components/ui/badge';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import type { ViewMode } from '@/hooks';
import type { User } from '../types';

interface UsersTableProps {
  data: User[];
  isLoading?: boolean;
  sort?: string;
  onSortChange?: (sort: string) => void;
  onEdit?: (user: User) => void;
  onDelete?: (user: User) => void;
  selectedIds?: number[];
  onSelectionChange?: (ids: number[]) => void;
  viewMode?: ViewMode;
  currentUserId?: number;
}

export function UsersTable({
  data,
  isLoading,
  sort,
  onSortChange,
  onEdit,
  onDelete,
  selectedIds = [],
  onSelectionChange,
  viewMode,
  currentUserId,
}: UsersTableProps) {

  const allSelected = data.length > 0 && selectedIds.length === data.length;
  const someSelected = selectedIds.length > 0 && selectedIds.length < data.length;

  const handleSelectAll = (checked: boolean) => {
    if (checked) {
      // Исключаем текущего пользователя из выделения
      onSelectionChange?.(data.filter((user) => user.id !== currentUserId).map((user) => user.id));
    } else {
      onSelectionChange?.([]);
    }
  };

  const handleSelectOne = (id: number, checked: boolean) => {
    if (checked) {
      onSelectionChange?.([...selectedIds, id]);
    } else {
      onSelectionChange?.(selectedIds.filter((selectedId) => selectedId !== id));
    }
  };


  const columns: Column<User>[] = [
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
      render: (user) => (
        <Checkbox
          checked={selectedIds.includes(user.id)}
          onCheckedChange={(checked) => handleSelectOne(user.id, !!checked)}
          onClick={(e: React.MouseEvent) => e.stopPropagation()}
          disabled={user.id === currentUserId}
          className="border-white/20 data-[state=checked]:bg-primary-500 data-[state=checked]:border-primary-500 disabled:opacity-30"
        />
      ),
    },
    {
      key: 'name',
      header: 'Имя',
      sortable: true,
      mobileTitle: true,
      render: (user) => (
        <div className="flex flex-col">
          <span className="font-medium text-white">{user.name}</span>
          {user.tenant && (
            <span className="text-xs text-slate-500">{user.tenant.name}</span>
          )}
        </div>
      ),
    },
    {
      key: 'email',
      header: 'Email',
      sortable: true,
      mobileSubtitle: true,
      render: (user) => (
        <div className="flex items-center gap-2">
          <span className="text-slate-300">{user.email}</span>
          {user.telegram_id && (
            <Tooltip>
              <TooltipTrigger asChild>
                <span className="text-xs text-primary-400 cursor-help">📱</span>
              </TooltipTrigger>
              <TooltipContent>
                Telegram: @{user.telegram_data?.username || user.telegram_id}
              </TooltipContent>
            </Tooltip>
          )}
        </div>
      ),
    },
    {
      key: 'is_approved',
      header: 'Статус',
      className: 'w-28',
      render: (user) => (
        user.is_approved ? (
          <Badge className="bg-green-500/20 text-green-400 border-green-500/30 hover:bg-green-500/30">
            <Check className="w-3 h-3 mr-1" />
            Одобрен
          </Badge>
        ) : (
          <Badge className="bg-red-500/20 text-red-400 border-red-500/30 hover:bg-red-500/30">
            <X className="w-3 h-3 mr-1" />
            Ожидает
          </Badge>
        )
      ),
    },
    {
      key: 'roles',
      header: 'Роли',
      render: (user) => (
        <div className="flex flex-wrap gap-1">
          {user.is_super_admin && (
            <StatusBadge label="Super Admin" variant="warning" />
          )}
          {user.roles.map((role) => (
            <StatusBadge
              key={role.id}
              label={role.name}
              variant={role.name === 'admin' ? 'info' : 'default'}
            />
          ))}
        </div>
      ),
    },
    {
      key: 'created_at',
      header: 'Создан',
      sortable: true,
      hideOnMobile: true,
      render: (user) => (
        <span className="text-slate-400 text-sm">
          {new Date(user.created_at).toLocaleDateString('ru-RU')}
        </span>
      ),
    },
    {
      key: 'actions',
      header: '',
      className: 'w-12',
      hideOnMobile: true,
      render: (user) => {
        if (user.id === currentUserId) return null;

        return (
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <button
                onClick={(e) => e.stopPropagation()}
                className="p-2 rounded-lg hover:bg-white/10 text-slate-400 hover:text-white transition-colors"
              >
                <MoreVertical className="w-4 h-4" />
              </button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="glass-panel border-white/10 bg-dark-800">
              <DropdownMenuItem
                onClick={(e) => {
                  e.stopPropagation();
                  onDelete?.(user);
                }}
                className="text-red-400 hover:text-red-300 hover:bg-red-500/10 cursor-pointer"
              >
                <Trash2 className="w-4 h-4 mr-2" />
                Удалить
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        );
      },
    },
  ];

  return (
    <DataTable
      data={data}
      columns={columns}
      sort={sort}
      onSortChange={onSortChange}
      onRowClick={onEdit}
      isLoading={isLoading}
      emptyMessage="Пользователи не найдены"
      getRowKey={(user) => user.id}
      viewMode={viewMode}
    />
  );
}
