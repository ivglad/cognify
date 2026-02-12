import { useState } from 'react';
import { Trash2 } from 'lucide-react';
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
import { selectIsSuperAdmin } from '@/features/auth/authSlice';
import { useChats, useChat, useDeleteChat } from './api';
import { ChatsTable, ChatViewSheet, DeleteChatDialog } from './components';
import type { Chat } from './types';

// Mock тенанты для Super Admin фильтра
const mockTenants = [
  { id: 1, name: 'Acme Corp' },
  { id: 2, name: 'TechStart' },
  { id: 3, name: 'GlobalTech' },
];

export function ChatHistoryPage() {
  const isSuperAdmin = useSelector(selectIsSuperAdmin);
  const tableState = useTableState({ defaultSort: '-last_message_at' });
  const { viewMode, setViewMode } = useViewMode();

  // Фильтр по организации (только для Super Admin)
  const [tenantFilter, setTenantFilter] = useState<string>('');

  // Состояние модальных окон
  const [selectedChatId, setSelectedChatId] = useState<string | null>(null);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [chatToDelete, setChatToDelete] = useState<Omit<Chat, 'messages'> | null>(null);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);

  // API
  const queryParams = {
    ...tableState.queryParams,
    tenant_id: tenantFilter ? parseInt(tenantFilter, 10) : undefined,
  };
  const { data, isLoading } = useChats(queryParams);
  const { data: selectedChat, isLoading: isChatLoading } = useChat(selectedChatId);
  const deleteMutation = useDeleteChat();

  // Обработчики
  const handleRowClick = (chat: Omit<Chat, 'messages'>) => {
    setSelectedChatId(chat.id);
  };

  const handleCloseChat = () => {
    setSelectedChatId(null);
  };

  const handleDeleteFromSheet = () => {
    if (selectedChat) {
      setChatToDelete(selectedChat);
      setDeleteOpen(true);
    }
  };

  const handleConfirmDelete = async () => {
    if (chatToDelete) {
      await deleteMutation.mutateAsync(chatToDelete.id);
      setDeleteOpen(false);
      setChatToDelete(null);
      // Закрываем sheet если удаляем открытый чат
      if (selectedChatId === chatToDelete.id) {
        setSelectedChatId(null);
      }
    }
  };

  const handleBulkDelete = async () => {
    for (const id of selectedIds) {
      await deleteMutation.mutateAsync(id);
    }
    setSelectedIds([]);
  };

  return (
    <div className="p-4 lg:p-8 space-y-4 lg:space-y-6">
      {/* Заголовок */}
      <div className="flex flex-col gap-3 lg:gap-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="min-w-0">
            <h1 className="text-2xl lg:text-4xl font-bold text-white tracking-tight">История чатов</h1>
            <p className="text-slate-400 text-sm lg:text-base mt-1">Просмотр диалогов пользователей</p>
          </div>
          <div className="flex gap-3 flex-shrink-0">
            {selectedIds.length > 0 && (
              <Button
                onClick={handleBulkDelete}
                variant="outline"
                className="border-red-500/30 text-red-400 hover:bg-red-500/20 flex-1 sm:flex-initial"
              >
                <Trash2 className="w-4 h-4 mr-2" />
                <span className="hidden xs:inline">Удалить </span>({selectedIds.length})
              </Button>
            )}
          </div>
        </div>

        {/* Фильтры */}
        <div className="flex flex-col sm:flex-row gap-3 lg:gap-4 flex-wrap">
          <div className="flex gap-3 items-center w-full sm:max-w-md">
            <SearchInput
              value={tableState.search}
              onChange={tableState.setSearch}
              placeholder="Поиск по имени или теме..."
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
                  {mockTenants.map((tenant) => (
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
      <ChatsTable
        data={data?.data ?? []}
        isLoading={isLoading}
        sort={tableState.sort}
        onSortChange={tableState.setSort}
        onRowClick={handleRowClick}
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

      {/* Просмотр чата */}
      <ChatViewSheet
        open={!!selectedChatId}
        onOpenChange={(open) => !open && handleCloseChat()}
        chat={selectedChat}
        isLoading={isChatLoading}
        onDelete={handleDeleteFromSheet}
        isDeleting={deleteMutation.isPending}
      />

      {/* Диалог подтверждения удаления */}
      <DeleteChatDialog
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
        chat={chatToDelete}
        onConfirm={handleConfirmDelete}
        isDeleting={deleteMutation.isPending}
      />
    </div>
  );
}
