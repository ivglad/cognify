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
    <div className="p-4 lg:p-8 space-y-4 lg:space-y-6">
      {/* Заголовок */}
      <div className="flex flex-col gap-3 lg:gap-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="min-w-0">
            <h1 className="text-2xl lg:text-4xl font-bold text-white tracking-tight">LLM Модели</h1>
            <p className="text-slate-400 text-sm lg:text-base mt-1">
              Управление моделями и приоритетами маршрутизации
            </p>
          </div>
          <Button onClick={handleCreate} className="bg-primary-500 hover:bg-primary-600 text-white flex-shrink-0">
            <Plus className="w-4 h-4 mr-2" />
            <span className="hidden sm:inline">Добавить модель</span>
            <span className="sm:hidden">Добавить</span>
          </Button>
        </div>

        {/* Поиск */}
        <div className="flex flex-col sm:flex-row gap-3 lg:gap-4">
          <SearchInput
            value={tableState.search}
            onChange={tableState.setSearch}
            placeholder="Поиск по названию модели..."
            className="w-full sm:max-w-md"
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
