import { useState } from 'react';
import { Plus } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { SearchInput, Pagination, ViewModeToggle } from '@/components/shared';
import { useTableState, useViewMode } from '@/hooks';
import {
  useLlmProfiles,
  useCreateLlmProfile,
  useUpdateLlmProfile,
  useDeleteLlmProfile,
} from './api';
import {
  LlmProfilesTable,
  LlmProfileFormSheet,
  DeleteLlmProfileDialog,
  LlmSystemSettingsCard,
} from './components';
import type { LlmRoutingProfile, CreateLlmProfileDto, UpdateLlmProfileDto } from './types';

export function LlmModelsPage() {
  const tableState = useTableState({ defaultSort: 'priority' });
  const { viewMode, setViewMode } = useViewMode();

  // Состояние модальных окон
  const [formOpen, setFormOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [selectedProfile, setSelectedProfile] = useState<LlmRoutingProfile | null>(null);

  // API
  const { data, isLoading } = useLlmProfiles(tableState.queryParams);
  const createMutation = useCreateLlmProfile();
  const updateMutation = useUpdateLlmProfile();
  const deleteMutation = useDeleteLlmProfile();

  // Обработчики
  const handleCreate = () => {
    setSelectedProfile(null);
    setFormOpen(true);
  };

  const handleEdit = (profile: LlmRoutingProfile) => {
    setSelectedProfile(profile);
    setFormOpen(true);
  };

  const handleDelete = (profile: LlmRoutingProfile) => {
    setSelectedProfile(profile);
    setDeleteOpen(true);
  };

  const handlePriorityChange = async (profile: LlmRoutingProfile, priority: number) => {
    await updateMutation.mutateAsync({ id: profile.id, priority });
  };

  const handleSubmit = async (formData: CreateLlmProfileDto | UpdateLlmProfileDto) => {
    if (selectedProfile) {
      await updateMutation.mutateAsync({ id: selectedProfile.id, ...formData });
    } else {
      await createMutation.mutateAsync(formData as CreateLlmProfileDto);
    }
    setFormOpen(false);
  };

  const handleConfirmDelete = async () => {
    if (selectedProfile) {
      await deleteMutation.mutateAsync(selectedProfile.id);
      setDeleteOpen(false);
    }
  };

  return (
    <div className="space-y-4 p-4 lg:space-y-6 lg:p-8">
      {/* Заголовок */}
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center lg:gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white lg:text-4xl">LLM Модели</h1>
          <p className="mt-1 text-sm text-slate-400 lg:text-base">
            Управление моделями и приоритетами маршрутизации
          </p>
        </div>
        <Button onClick={handleCreate} className="bg-primary-500 hover:bg-primary-600 text-white">
          <Plus className="mr-2 h-4 w-4" />
          Добавить модель
        </Button>
      </div>

      {/* Системные настройки */}
      <LlmSystemSettingsCard />

      {/* Поиск */}

      {/* Поиск */}
      <div className="flex flex-col gap-3 sm:flex-row lg:gap-4">
        <div className="flex gap-3 items-center w-full sm:max-w-md">
          <SearchInput
            value={tableState.search}
            onChange={tableState.setSearch}
            placeholder="Поиск по названию модели..."
            className="flex-1"
          />
          <ViewModeToggle viewMode={viewMode} onChange={setViewMode} />
        </div>
      </div>

      {/* Таблица */}
      <LlmProfilesTable
        data={data?.data ?? []}
        isLoading={isLoading}
        sort={tableState.sort}
        onSortChange={tableState.setSort}
        onEdit={handleEdit}
        onDelete={handleDelete}
        onPriorityChange={handlePriorityChange}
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
      <LlmProfileFormSheet
        open={formOpen}
        onOpenChange={setFormOpen}
        profile={selectedProfile}
        onSubmit={handleSubmit}
        isSubmitting={createMutation.isPending || updateMutation.isPending}
      />

      {/* Диалог подтверждения удаления */}
      <DeleteLlmProfileDialog
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
        profile={selectedProfile}
        onConfirm={handleConfirmDelete}
        isDeleting={deleteMutation.isPending}
      />
    </div>
  );
}
