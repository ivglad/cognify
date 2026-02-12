import { useState } from 'react';
import { Plus, Trash2 } from 'lucide-react';
import { useSelector } from 'react-redux';
import { Button } from '@/components/ui/button';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { SearchInput, Pagination, ViewModeToggle } from '@/components/shared';
import { useTableState, useViewMode } from '@/hooks';
import { selectIsSuperAdmin, selectUser } from '@/features/auth/authSlice';
import {
  useUsers,
  useAvailableRoles,
  useCreateUser,
  useUpdateUser,
  useDeleteUser,
} from './api';
import { useOrganizations } from '@/features/organizations/api';
import {
  UsersTable,
  UserFormSheet,
  DeleteUserDialog,
  BulkDeleteUsersDialog,
} from './components';
import type { User, CreateUserDto } from './types';

export function UsersPage() {
  const isSuperAdmin = useSelector(selectIsSuperAdmin);
  const currentUser = useSelector(selectUser);
  const tableState = useTableState({ defaultSort: '-created_at' });
  const { viewMode, setViewMode } = useViewMode();

  // Загрузка организаций (для Super Admin)
  const { data: organizationsData } = useOrganizations({ per_page: 100 });
  const tenants = organizationsData?.data ?? [];

  // Фильтр по организации (только для Super Admin)
  const [tenantFilter, setTenantFilter] = useState<string>('');

  // Состояние модальных окон
  const [formOpen, setFormOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [bulkDeleteOpen, setBulkDeleteOpen] = useState(false);
  const [selectedUser, setSelectedUser] = useState<User | null>(null);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);

  // API
  const queryParams = {
    ...tableState.queryParams,
    tenant_id: tenantFilter ? parseInt(tenantFilter, 10) : undefined,
  };
  const { data, isLoading } = useUsers(queryParams);
  const { data: roles = [] } = useAvailableRoles(tenantFilter ? parseInt(tenantFilter, 10) : undefined);
  const createMutation = useCreateUser();
  const updateMutation = useUpdateUser();
  const deleteMutation = useDeleteUser();

  // Обработчики
  const handleCreate = () => {
    setSelectedUser(null);
    setFormOpen(true);
  };

  const handleEdit = (user: User) => {
    setSelectedUser(user);
    setFormOpen(true);
  };

  const handleDelete = (user: User) => {
    setSelectedUser(user);
    setDeleteOpen(true);
  };


  const handleSubmit = async (formData: CreateUserDto) => {
    if (selectedUser) {
      await updateMutation.mutateAsync({ id: selectedUser.id, ...formData });
    } else {
      await createMutation.mutateAsync(formData);
    }
    setFormOpen(false);
  };

  const handleConfirmDelete = async () => {
    if (selectedUser) {
      await deleteMutation.mutateAsync(selectedUser.id);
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
            <h1 className="text-2xl lg:text-4xl font-bold text-white tracking-tight">Пользователи</h1>
            <p className="text-slate-400 text-sm lg:text-base mt-1">Управление пользователями системы</p>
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

        {/* Фильтры */}
        <div className="flex flex-col sm:flex-row gap-3 lg:gap-4 flex-wrap">
          <div className="flex gap-3 items-center w-full sm:max-w-md">
            <SearchInput
              value={tableState.search}
              onChange={tableState.setSearch}
              placeholder="Поиск по имени или email..."
              className="flex-1"
            />
            <ViewModeToggle viewMode={viewMode} onChange={setViewMode} />
          </div>
          <div className="flex gap-3 flex-1 sm:flex-initial">

            {/* Фильтр по организации (только для Super Admin) */}
            {isSuperAdmin && (
              <Select value={tenantFilter} onValueChange={(v) => setTenantFilter(v === 'all' ? '' : v)}>
                <SelectTrigger className="w-full sm:w-[200px] glass-input border-white/10 text-white">
                  <SelectValue placeholder="Все организации" />
                </SelectTrigger>
                <SelectContent className="glass-panel border-white/10">
                  <SelectItem value="all">Все организации</SelectItem>
                  {tenants.map((tenant) => (
                    <SelectItem key={tenant.id} value={tenant.id.toString()}>
                      {tenant.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            )}
          </div>
        </div>
      </div>

      {/* Таблица */}
      <UsersTable
        data={data?.data ?? []}
        isLoading={isLoading}
        sort={tableState.sort}
        onSortChange={tableState.setSort}
        onEdit={handleEdit}
        onDelete={handleDelete}
        selectedIds={selectedIds}
        onSelectionChange={setSelectedIds}
        viewMode={viewMode}
        currentUserId={currentUser?.id}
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
      <UserFormSheet
        open={formOpen}
        onOpenChange={setFormOpen}
        user={selectedUser}
        onSubmit={handleSubmit}
        onDelete={handleDelete}
        isSubmitting={createMutation.isPending || updateMutation.isPending}
        roles={roles}
        tenants={tenants}
        currentUserId={currentUser?.id}
      />

      {/* Диалог подтверждения удаления */}
      <DeleteUserDialog
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
        user={selectedUser}
        onConfirm={handleConfirmDelete}
        isDeleting={deleteMutation.isPending}
      />

      {/* Диалог подтверждения массового удаления */}
      <BulkDeleteUsersDialog
        open={bulkDeleteOpen}
        onOpenChange={setBulkDeleteOpen}
        count={selectedIds.length}
        onConfirm={handleBulkDelete}
        isDeleting={deleteMutation.isPending}
      />
    </div>
  );
}
