import { Trash2, MoreVertical, ShieldAlert } from 'lucide-react';
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { DataTable, type Column } from '@/components/shared';
import { Checkbox } from '@/components/ui/checkbox';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { useAppSelector } from '@/app/store';
import { selectIsSuperAdmin } from '@/features/auth';
import type { ViewMode } from '@/hooks';
import type { Role } from '../types';

interface RolesTableProps {
  data: Role[];
  isLoading?: boolean;
  sort?: string;
  onSortChange?: (sort: string) => void;
  onEdit?: (role: Role) => void;
  onDelete?: (role: Role) => void;
  selectedIds?: number[];
  onSelectionChange?: (ids: number[]) => void;
  viewMode?: ViewMode;
}

export function RolesTable({
  data,
  isLoading,
  sort,
  onSortChange,
  onEdit,
  onDelete,
  selectedIds = [],
  onSelectionChange,
  viewMode,
}: RolesTableProps) {
  const isSuperAdmin = useAppSelector(selectIsSuperAdmin);

  // Системные роли нельзя удалять никогда
  const PROTECTED_ROLE_NAMES = ['админ', 'пользователь'];

  // Роль защищена только если системная
  const isRoleProtected = (role: Role) =>
    PROTECTED_ROLE_NAMES.includes(role.name.toLowerCase());

  const deletableRoles = data.filter((role) => !isRoleProtected(role));
  const allSelected = deletableRoles.length > 0 && deletableRoles.every((r) => selectedIds.includes(r.id));
  const someSelected = selectedIds.length > 0 && !allSelected;

  const handleSelectAll = (checked: boolean) => {
    if (checked) {
      // Выделяем только удаляемые роли
      onSelectionChange?.(deletableRoles.map((role) => role.id));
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

  const columns: Column<Role>[] = [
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
      render: (role) => {
        const protected_ = isRoleProtected(role);
        return (
          <Checkbox
            checked={selectedIds.includes(role.id)}
            onCheckedChange={(checked) => handleSelectOne(role.id, !!checked)}
            onClick={(e: React.MouseEvent) => e.stopPropagation()}
            disabled={protected_}
            className="border-white/20 data-[state=checked]:bg-primary-500 data-[state=checked]:border-primary-500 disabled:opacity-30"
          />
        );
      },
    },
    {
      key: 'name',
      header: 'Название',
      sortable: true,
      mobileTitle: true,
      render: (role) => <span className="font-medium text-white">{role.name}</span>,
    },
    // Организация (только для Super Admin)
    ...(isSuperAdmin
      ? [
          {
            key: 'tenant' as const,
            header: 'Организация',
            render: (role: Role) => (
              <span className="text-slate-300">
                {role.tenant?.name ?? <span className="text-primary-400">Глобальная</span>}
              </span>
            ),
          },
        ]
      : []),
    {
      key: 'users_count',
      header: 'Пользователей',
      className: 'text-center',
      render: (role) => (
        <span className="text-slate-300 px-2 py-1 rounded bg-white/5">
          {role.users_count}
        </span>
      ),
    },
    {
      key: 'created_at',
      header: 'Создана',
      sortable: true,
      hideOnMobile: true,
      render: (role) => (
        <span className="text-slate-400 text-sm">
          {new Date(role.created_at).toLocaleDateString('ru-RU')}
        </span>
      ),
    },
    {
      key: 'actions',
      header: '',
      className: 'w-12',
      hideOnMobile: true,
      render: (role) => {
        const protected_ = isRoleProtected(role);

        if (protected_) {
          return (
            <Tooltip>
              <TooltipTrigger asChild>
                <div className="p-2 text-slate-600">
                  <ShieldAlert className="w-4 h-4" />
                </div>
              </TooltipTrigger>
              <TooltipContent side="left" collisionPadding={8}>
                Системная роль
              </TooltipContent>
            </Tooltip>
          );
        }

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
                  onDelete?.(role);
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
      isLoading={isLoading}
      emptyMessage="Роли не найдены"
      onRowClick={onEdit}
      viewMode={viewMode}
    />
  );
}
