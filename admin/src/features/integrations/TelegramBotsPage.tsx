import { useState } from 'react';
import { SearchInput, ViewModeToggle } from '@/components/shared';
import { useTableState, useViewMode } from '@/hooks';
import { useAppSelector } from '@/app/store';
import { selectSelectedTenantId } from '@/features/auth';
import { useTelegramBots, useUpdateTelegramBot, useResetTelegramBot } from './api';
import { TelegramBotsTable, TelegramBotEditSheet } from './components';
import type { TelegramBot, UpdateTelegramBotDto } from './types';

export function TelegramBotsPage() {
  const tableState = useTableState({ defaultSort: '-updated_at' });
  const { viewMode, setViewMode } = useViewMode();
  const selectedTenantId = useAppSelector(selectSelectedTenantId);

  // Состояние модальных окон
  const [editOpen, setEditOpen] = useState(false);
  const [selectedBot, setSelectedBot] = useState<TelegramBot | null>(null);

  // API
  const { data, isLoading } = useTelegramBots({
    ...tableState.queryParams,
    tenant_id: selectedTenantId ?? undefined,
  });
  const updateMutation = useUpdateTelegramBot();
  const resetMutation = useResetTelegramBot();

  // Обработчики
  const handleEdit = (bot: TelegramBot) => {
    setSelectedBot(bot);
    setEditOpen(true);
  };

  const handleSubmit = async (formData: UpdateTelegramBotDto) => {
    if (selectedBot) {
      await updateMutation.mutateAsync({ id: selectedBot.id, ...formData });
      setEditOpen(false);
    }
  };

  const handleReset = async (id: number) => {
    await resetMutation.mutateAsync(id);
    setEditOpen(false);
  };

  return (
    <div className="p-4 lg:p-8 space-y-4 lg:space-y-6">
      {/* Заголовок */}
      <div className="min-w-0">
        <h1 className="text-2xl lg:text-4xl font-bold text-white tracking-tight">Telegram боты</h1>
        <p className="text-slate-400 text-sm lg:text-base mt-1">
          Настройка интеграции с Telegram для каждой организации
        </p>
      </div>

      {/* Поиск */}
      <div className="flex flex-col sm:flex-row gap-3 lg:gap-4">
        <div className="flex gap-3 items-center w-full sm:max-w-md">
          <SearchInput
            value={tableState.search}
            onChange={tableState.setSearch}
            placeholder="Поиск по username..."
            className="flex-1"
          />
          <ViewModeToggle viewMode={viewMode} onChange={setViewMode} />
        </div>
      </div>

      {/* Таблица */}
      <TelegramBotsTable
        data={data?.data ?? []}
        isLoading={isLoading}
        onEdit={handleEdit}
        viewMode={viewMode}
      />

      {/* Форма редактирования */}
      <TelegramBotEditSheet
        open={editOpen}
        onOpenChange={setEditOpen}
        bot={selectedBot}
        onSubmit={handleSubmit}
        onReset={handleReset}
        isSubmitting={updateMutation.isPending}
        isResetting={resetMutation.isPending}
      />
    </div>
  );
}
