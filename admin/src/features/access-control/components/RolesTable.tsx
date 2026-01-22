import { Pencil, Trash2 } from 'lucide-react';
import { DataTable, type Column } from '@/components/shared';
import { Checkbox } from '@/components/ui/checkbox';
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

  const allSelected = data.length > 0 && selectedIds.length === data.length;
  const someSelected = selectedIds.length > 0 && selectedIds.length < data.length;

  const handleSelectAll = (checked: boolean) => {
    if (checked) {
      onSelectionChange?.(data.map((role) => role.id));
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
      render: (role) => (
        <Checkbox
          checked={selectedIds.includes(role.id)}
          onCheckedChange={(checked) => handleSelectOne(role.id, !!checked)}
          onClick={(e) => e.stopPropagation()}
          className="border-white/20 data-[state=checked]:bg-primary-500 data-[state=checked]:border-primary-500"
        />
      ),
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
      key: 'permissions_count',
      header: 'Разрешений',
      className: 'text-center',
      render: (role) => (
        <span className="text-slate-300 px-2 py-1 rounded bg-white/5">
          {role.permissions_count}
        </span>
      ),
    },
    {
      key: 'guard_name',
      header: 'Guard',
      hideOnMobile: true,
      render: (role) => (
        <code className="text-xs text-slate-400 bg-white/5 px-2 py-1 rounded">
          {role.guard_name}
        </code>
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
      className: 'w-24',
      hideOnMobile: true,
      render: (role) => (
        <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
          <button
            onClick={(e) => {
              e.stopPropagation();
              onEdit?.(role);
            }}
            className="p-2 rounded-lg hover:bg-white/10 text-slate-400 hover:text-white transition-colors"
          >
            <Pencil className="w-4 h-4" />
          </button>
          <button
            onClick={(e) => {
              e.stopPropagation();
              onDelete?.(role);
            }}
            className="p-2 rounded-lg hover:bg-red-500/20 text-slate-400 hover:text-red-400 transition-colors"
          >
            <Trash2 className="w-4 h-4" />
          </button>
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
      emptyMessage="Роли не найдены"
      onRowClick={onEdit}
      viewMode={viewMode}
    />
  );
}
