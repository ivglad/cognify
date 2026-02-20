import { useState } from 'react';
import { Plus, Trash2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { SearchInput, Pagination, ViewModeToggle } from '@/components/shared';
import { useTableState, useViewMode } from '@/hooks';
import {
  useOrganizations,
  useCreateOrganization,
  useUpdateOrganization,
  useDeleteOrganization,
} from './api';
import {
  OrganizationsTable,
  OrganizationFormSheet,
  DeleteConfirmDialog,
  BulkDeleteDialog,
} from './components';
import type { Organization, CreateOrganizationDto, AccessType, AccessStatus } from './types';

interface OrgFilters {
  access_type?: AccessType | '';
  access_status?: AccessStatus | '';
}

export function OrganizationsPage() {
  const tableState = useTableState<OrgFilters>({ defaultSort: '-created_at', defaultFilters: {} });
  const { viewMode, setViewMode } = useViewMode();

  // Состояние модальных окон
  const [formOpen, setFormOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [bulkDeleteOpen, setBulkDeleteOpen] = useState(false);
  const [selectedOrg, setSelectedOrg] = useState<Organization | null>(null);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);

  // API
  const { data, isLoading } = useOrganizations(tableState.queryParams);
  const createMutation = useCreateOrganization();
  const updateMutation = useUpdateOrganization();
  const deleteMutation = useDeleteOrganization();

  // Обработчики
  const handleCreate = () => {
    setSelectedOrg(null);
    setFormOpen(true);
  };

  const handleEdit = (org: Organization) => {
    setSelectedOrg(org);
    setFormOpen(true);
  };

  const handleDelete = (org: Organization) => {
    setSelectedOrg(org);
    setDeleteOpen(true);
  };

  const handleSubmit = async (formData: CreateOrganizationDto) => {
    if (selectedOrg) {
      await updateMutation.mutateAsync({ id: selectedOrg.id, ...formData });
    } else {
      await createMutation.mutateAsync(formData);
    }
    setFormOpen(false);
  };

  const handleConfirmDelete = async () => {
    if (selectedOrg) {
      await deleteMutation.mutateAsync(selectedOrg.id);
      setDeleteOpen(false);
    }
  };

  const handleBulkDelete = async () => {
    // Удаляем по одному (можно оптимизировать через batch endpoint)
    for (const id of selectedIds) {
      await deleteMutation.mutateAsync(id);
    }
    setSelectedIds([]);
    setBulkDeleteOpen(false);
  };

  return (
    <div className="p-4 lg:p-8 space-y-4 lg:space-y-6">
      {/* Заголовок */}
      <div className="flex flex-col gap-3 lg:gap-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="min-w-0">
            <h1 className="text-2xl lg:text-4xl font-bold text-white tracking-tight">Организации</h1>
            <p className="text-slate-400 text-sm lg:text-base mt-1">Управление тенантами системы</p>
          </div>
          <div className="flex gap-3 flex-shrink-0">
            {selectedIds.length > 0 && (
              <Button
                onClick={() => setBulkDeleteOpen(true)}
                variant="outline"
                className="border-red-500/30 text-red-400 hover:bg-red-500/20 flex-1 sm:flex-initial"
              >
                <Trash2 className="w-4 h-4 mr-2" />
                <span className="hidden xs:inline">Удалить </span>({selectedIds.length})
              </Button>
            )}
            <Button onClick={handleCreate} className="bg-primary-500 hover:bg-primary-600 text-white flex-1 sm:flex-initial">
              <Plus className="w-4 h-4 mr-2" />
              Создать
            </Button>
          </div>
        </div>

        {/* Поиск и фильтры */}
        <div className="flex flex-col sm:flex-row gap-3 lg:gap-4 flex-wrap">
          <div className="flex gap-3 items-center w-full sm:max-w-md">
            <SearchInput
              value={tableState.search}
              onChange={tableState.setSearch}
              placeholder="Поиск по названию или slug..."
              className="flex-1"
            />
            <ViewModeToggle viewMode={viewMode} onChange={setViewMode} />
          </div>

          {/* Фильтры доступа */}
          <div className="flex gap-2 flex-wrap">
            <select
              value={tableState.filters.access_type ?? ''}
              onChange={(e) => tableState.updateFilter('access_type', e.target.value as AccessType | '')}
              className="glass-input border border-white/10 text-slate-300 bg-dark-800/60 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-primary-500/50"
            >
              <option value="">Все типы</option>
              <option value="regular">Regular</option>
              <option value="demo">Demo</option>
            </select>

            <select
              value={tableState.filters.access_status ?? ''}
              onChange={(e) => tableState.updateFilter('access_status', e.target.value as AccessStatus | '')}
              className="glass-input border border-white/10 text-slate-300 bg-dark-800/60 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-primary-500/50"
            >
              <option value="">Все статусы</option>
              <option value="active">Активен</option>
              <option value="expired">Истёк</option>
              <option value="blocked">Заблокирован</option>
            </select>

            {(tableState.filters.access_type || tableState.filters.access_status) && (
              <button
                onClick={tableState.resetFilters}
                className="text-xs text-slate-400 hover:text-white px-2 py-1 rounded hover:bg-white/10 transition-colors"
              >
                Сбросить
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Таблица */}
      <OrganizationsTable
        data={data?.data ?? []}
        isLoading={isLoading}
        sort={tableState.sort}
        onSortChange={tableState.setSort}
        onEdit={handleEdit}
        onDelete={handleDelete}
        selectedIds={selectedIds}
        onSelectionChange={setSelectedIds}
        viewMode={viewMode}
      />

      {/* Пагинация */}
      {data?.meta && (
        <Pagination
          currentPage={data.meta.current_page}
          lastPage={data.meta.last_page}
          onPageChange={tableState.setPage}
        />
      )}

      {/* Форма создания/редактирования */}
      <OrganizationFormSheet
        open={formOpen}
        onOpenChange={setFormOpen}
        organization={selectedOrg}
        onSubmit={handleSubmit}
        isSubmitting={createMutation.isPending || updateMutation.isPending}
      />

      {/* Диалог подтверждения удаления */}
      <DeleteConfirmDialog
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
        organization={selectedOrg}
        onConfirm={handleConfirmDelete}
        isDeleting={deleteMutation.isPending}
      />

      {/* Диалог подтверждения массового удаления */}
      <BulkDeleteDialog
        open={bulkDeleteOpen}
        onOpenChange={setBulkDeleteOpen}
        count={selectedIds.length}
        onConfirm={handleBulkDelete}
        isDeleting={deleteMutation.isPending}
      />
    </div>
  );
}
