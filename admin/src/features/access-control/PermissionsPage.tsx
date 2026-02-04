import { useState } from 'react';
import { Plus, Trash2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { SearchInput, Pagination, ViewModeToggle } from '@/components/shared';
import { useTableState, useViewMode } from '@/hooks';
import { useAppSelector } from '@/app/store';
import { selectSelectedTenantId } from '@/features/auth';
import { usePermissions, useCreatePermission, useUpdatePermission, useDeletePermission } from './api';
import {
  PermissionsTable,
  PermissionFormSheet,
  DeleteConfirmDialog,
  BulkDeleteDialog,
} from './components';
import type { Permission, CreatePermissionDto } from './types';

export function PermissionsPage() {
  const tableState = useTableState({ defaultSort: 'name' });
  const { viewMode, setViewMode } = useViewMode();
  const selectedTenantId = useAppSelector(selectSelectedTenantId);

  // Состояние модальных окон
  const [formOpen, setFormOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [bulkDeleteOpen, setBulkDeleteOpen] = useState(false);
  const [selectedPermission, setSelectedPermission] = useState<Permission | null>(null);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);

  // API
  const { data, isLoading } = usePermissions({
    ...tableState.queryParams,
    tenant_id: selectedTenantId ?? undefined,
  });
  const createMutation = useCreatePermission();
  const updateMutation = useUpdatePermission();
  const deleteMutation = useDeletePermission();

  // Обработчики
  const handleCreate = () => {
    setSelectedPermission(null);
    setFormOpen(true);
  };

  const handleEdit = (permission: Permission) => {
    setSelectedPermission(permission);
    setFormOpen(true);
  };

  const handleDelete = (permission: Permission) => {
    setSelectedPermission(permission);
    setDeleteOpen(true);
  };

  const handleSubmit = async (formData: CreatePermissionDto) => {
    if (selectedPermission) {
      await updateMutation.mutateAsync({ id: selectedPermission.id, ...formData });
    } else {
      await createMutation.mutateAsync(formData);
    }
    setFormOpen(false);
  };

  const handleConfirmDelete = async () => {
    if (selectedPermission) {
      await deleteMutation.mutateAsync(selectedPermission.id);
      setDeleteOpen(false);
    }
  };

  const handleBulkDelete = async () => {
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
            <h1 className="text-2xl lg:text-4xl font-bold text-white tracking-tight">Разрешения</h1>
            <p className="text-slate-400 text-sm lg:text-base mt-1">
              Управление разрешениями системы
            </p>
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
              <span className="hidden sm:inline">Создать разрешение</span>
              <span className="sm:hidden">Создать</span>
            </Button>
          </div>
        </div>

        {/* Поиск */}
        <div className="flex flex-col sm:flex-row gap-3 lg:gap-4">
          <SearchInput
            value={tableState.search}
            onChange={tableState.setSearch}
            placeholder="Поиск по названию..."
            className="w-full sm:max-w-md"
          />
          <ViewModeToggle viewMode={viewMode} onChange={setViewMode} />
        </div>
      </div>

      {/* Таблица */}
      <PermissionsTable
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
      {data?.meta && data.meta.last_page > 1 && (
        <Pagination
          currentPage={data.meta.current_page}
          lastPage={data.meta.last_page}
          onPageChange={tableState.setPage}
        />
      )}

      {/* Форма создания/редактирования */}
      <PermissionFormSheet
        open={formOpen}
        onOpenChange={setFormOpen}
        permission={selectedPermission}
        onSubmit={handleSubmit}
        isSubmitting={createMutation.isPending || updateMutation.isPending}
      />

      {/* Диалог подтверждения удаления */}
      <DeleteConfirmDialog
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
        title="Удалить разрешение?"
        itemName={selectedPermission?.name ?? null}
        description="Роли с этим разрешением потеряют его."
        onConfirm={handleConfirmDelete}
        isDeleting={deleteMutation.isPending}
      />

      {/* Диалог массового удаления */}
      <BulkDeleteDialog
        open={bulkDeleteOpen}
        onOpenChange={setBulkDeleteOpen}
        count={selectedIds.length}
        itemType="разрешений"
        onConfirm={handleBulkDelete}
        isDeleting={deleteMutation.isPending}
      />
    </div>
  );
}
