import { Pencil, Trash2 } from 'lucide-react';
import { DataTable, type Column, StatusBadge } from '@/components/shared';
import { Checkbox } from '@/components/ui/checkbox';
import type { ViewMode } from '@/hooks';
import type { Organization } from '../types';
import { DemoBadge } from './DemoBadge';

interface OrganizationsTableProps {
  data: Organization[];
  isLoading?: boolean;
  sort?: string;
  onSortChange?: (sort: string) => void;
  onEdit?: (org: Organization) => void;
  onDelete?: (org: Organization) => void;
  selectedIds?: number[];
  onSelectionChange?: (ids: number[]) => void;
  viewMode?: ViewMode;
}

export function OrganizationsTable({
  data,
  isLoading,
  sort,
  onSortChange,
  onEdit,
  onDelete,
  selectedIds = [],
  onSelectionChange,
  viewMode,
}: OrganizationsTableProps) {
  const allSelected = data.length > 0 && selectedIds.length === data.length;
  const someSelected = selectedIds.length > 0 && selectedIds.length < data.length;

  const handleSelectAll = (checked: boolean) => {
    if (checked) {
      onSelectionChange?.(data.map((org) => org.id));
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

  const columns: Column<Organization>[] = [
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
      render: (org) => (
        <Checkbox
          checked={selectedIds.includes(org.id)}
          onCheckedChange={(checked) => handleSelectOne(org.id, !!checked)}
          onClick={(e) => e.stopPropagation()}
          className="border-white/20 data-[state=checked]:bg-primary-500 data-[state=checked]:border-primary-500"
        />
      ),
    },
    {
      key: 'id',
      header: 'ID',
      sortable: true,
      className: 'w-20',
      hideOnMobile: true,
    },
    {
      key: 'name',
      header: 'Название',
      sortable: true,
      mobileTitle: true,
      render: (org) => <span className="font-medium text-white">{org.name}</span>,
    },
    {
      key: 'slug',
      header: 'Slug',
      mobileSubtitle: true,
      render: (org) => <code className="text-xs text-slate-400 bg-white/5 px-2 py-1 rounded">{org.slug}</code>,
    },
    {
      key: 'users_count',
      header: 'Пользователей',
      sortable: true,
      className: 'text-center',
      render: (org) => <span className="text-slate-300">{org.users_count} польз.</span>,
    },
    {
      key: 'is_active',
      header: 'Статус',
      render: (org) => (
        <StatusBadge
          label={org.is_active ? 'Активна' : 'Неактивна'}
          variant={org.is_active ? 'success' : 'default'}
        />
      ),
    },
    {
      key: 'access_type',
      header: 'Доступ',
      sortable: true,
      hideOnMobile: true,
      render: (org) => (
        <DemoBadge
          accessType={org.access_type}
          accessStatus={org.access_status}
          accessExpiresAt={org.access_expires_at}
        />
      ),
    },
    {
      key: 'created_at',
      header: 'Создана',
      sortable: true,
      hideOnMobile: true,
      render: (org) => (
        <span className="text-slate-400 text-sm">
          {new Date(org.created_at).toLocaleDateString('ru-RU')}
        </span>
      ),
    },
    {
      key: 'actions',
      header: '',
      className: 'w-24',
      hideOnMobile: true,
      render: (org) => (
        <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
          <button
            onClick={(e) => {
              e.stopPropagation();
              onEdit?.(org);
            }}
            className="p-2 rounded-lg hover:bg-white/10 text-slate-400 hover:text-white transition-colors"
          >
            <Pencil className="w-4 h-4" />
          </button>
          <button
            onClick={(e) => {
              e.stopPropagation();
              onDelete?.(org);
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
      emptyMessage="Организации не найдены"
      onRowClick={onEdit}
      viewMode={viewMode}
    />
  );
}
