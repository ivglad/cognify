import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type { Chat, ChatsListParams, PaginatedResponse } from '../types';
import { getMockChats, getMockChat, deleteMockChat } from '../mocks';

// Флаг для использования mock данных
const USE_MOCK = false;

// Получить список чатов
export function useChats(params: ChatsListParams) {
  return useQuery({
    queryKey: ['chats', 'list', params],
    queryFn: async () => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 300));
        return getMockChats(params);
      }
      // Реальный API будет использовать существующий endpoint chat-histories
      // с группировкой на стороне backend или frontend
      const response = await api.get<{ success: boolean } & PaginatedResponse<Omit<Chat, 'messages'>>>('/admin/chats', { params });
      return { data: response.data.data, meta: response.data.meta };
    },
  });
}

// Получить чат по ID с сообщениями
export function useChat(chatId: string | null) {
  return useQuery({
    queryKey: ['chats', chatId],
    queryFn: async () => {
      if (!chatId) return null;
      
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 200));
        return getMockChat(chatId);
      }
      const response = await api.get<{ success: boolean; data: Chat }>(`/admin/chats/${chatId}`);
      return response.data.data;
    },
    enabled: !!chatId,
  });
}

// Удалить чат
export function useDeleteChat() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (chatId: string) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 300));
        return deleteMockChat(chatId);
      }
      await api.delete(`/admin/chats/${chatId}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['chats', 'list'] });
    },
  });
}

// Массовое удаление чатов
export function useBulkDeleteChats() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (chatIds: string[]) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        chatIds.forEach((id) => deleteMockChat(id));
        return;
      }
      await api.delete('/admin/chats', { data: { ids: chatIds } });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['chats', 'list'] });
    },
  });
}
