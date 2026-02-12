import { useState } from 'react';
import { Plus, Trash2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { SearchInput, Pagination, ViewModeToggle } from '@/components/shared';
import { useTableState, useViewMode } from '@/hooks';
import { useAppSelector } from '@/app/store';
import { selectSelectedTenantId } from '@/features/auth';
import { useRoles, useRole, useCreateRole, useUpdateRole, useDeleteRole } from './api';
import {
  RolesTable,
  RoleFormSheet,
  DeleteConfirmDialog,
  BulkDeleteDialog,
} from './components';
import type { Role, CreateRoleDto } from './types';

export function RolesPage() {
  const tableState = useTableState({ defaultSort: '-created_at' });
  const { viewMode, setViewMode } = useViewMode();
  const selectedTenantId = useAppSelector(selectSelectedTenantId);

  // Состояние модальных окон
  const [formOpen, setFormOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [bulkDeleteOpen, setBulkDeleteOpen] = useState(false);
  const [selectedRole, setSelectedRole] = useState<Role | null>(null);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);

  // API
  const { data, isLoading } = useRoles({
    ...tableState.queryParams,
    tenant_id: selectedTenantId ?? undefined,
  });
  // Подгрузка полных данных роли при редактировании (включая users)
  const { data: detailedRole } = useRole(selectedRole?.id ?? null);

  const createMutation = useCreateRole();
  const updateMutation = useUpdateRole();
  const deleteMutation = useDeleteRole();

  // Обработчики
  const handleCreate = () => {
    setSelectedRole(null);
    setFormOpen(true);
  };

  const handleEdit = (role: Role) => {
    setSelectedRole(role);
    setFormOpen(true);
  };

  const handleDelete = (role: Role) => {
    setSelectedRole(role);
    setDeleteOpen(true);
  };

  const handleSubmit = async (formData: CreateRoleDto) => {
    if (selectedRole) {
      await updateMutation.mutateAsync({ id: selectedRole.id, ...formData });
    } else {
      await createMutation.mutateAsync(formData);
    }
    setFormOpen(false);
  };

  const handleConfirmDelete = async () => {
    if (selectedRole) {
      await deleteMutation.mutateAsync(selectedRole.id);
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
            <h1 className="text-2xl lg:text-4xl font-bold text-white tracking-tight">Роли</h1>
            <p className="text-slate-400 text-sm lg:text-base mt-1">
              Управление ролями и их разрешениями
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
              <span className="hidden sm:inline">Создать роль</span>
              <span className="sm:hidden">Создать</span>
            </Button>
          </div>
        </div>

        {/* Поиск */}
        <div className="flex flex-col sm:flex-row gap-3 lg:gap-4">
          <div className="flex gap-3 items-center w-full sm:max-w-md">
            <SearchInput
              value={tableState.search}
              onChange={tableState.setSearch}
              placeholder="Поиск по названию..."
              className="flex-1"
            />
            <ViewModeToggle viewMode={viewMode} onChange={setViewMode} />
          </div>
        </div>
      </div>

      {/* Таблица */}
      <RolesTable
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
      <RoleFormSheet
        open={formOpen}
        onOpenChange={setFormOpen}
        role={selectedRole ? (detailedRole ?? selectedRole) : null}
        onSubmit={handleSubmit}
        onDelete={handleDelete}
        isSubmitting={createMutation.isPending || updateMutation.isPending}
      />

      {/* Диалог подтверждения удаления */}
      <DeleteConfirmDialog
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
        title="Удалить роль?"
        itemName={selectedRole?.name ?? null}
        description={
          selectedRole && selectedRole.users_count > 0
            ? `${selectedRole.users_count} польз. будут переведены в роль «пользователь».`
            : undefined
        }
        onConfirm={handleConfirmDelete}
        isDeleting={deleteMutation.isPending}
      />

      {/* Диалог массового удаления */}
      <BulkDeleteDialog
        open={bulkDeleteOpen}
        onOpenChange={setBulkDeleteOpen}
        count={selectedIds.length}
        itemType="ролей"
        description={
          data?.data.some((r) => selectedIds.includes(r.id) && r.users_count > 0)
            ? 'Пользователи удаляемых ролей будут переведены в роль «пользователь».'
            : undefined
        }
        onConfirm={handleBulkDelete}
        isDeleting={deleteMutation.isPending}
      />
    </div>
  );
}
