import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type { TelegramBot, UpdateTelegramBotDto, ListParams, PaginatedResponse } from '../types';
import { getMockTelegramBots, getMockTelegramBot } from '../mocks';

// Флаг для использования mock данных
const USE_MOCK = false;

export function useTelegramBots(params: ListParams) {
  return useQuery({
    queryKey: ['integrations', 'telegram', 'list', params],
    queryFn: async () => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 400));
        return getMockTelegramBots(params);
      }

      const { data } = await api.get<{ success: boolean } & PaginatedResponse<TelegramBot>>(
        '/admin/integrations/telegram',
        { params }
      );
      return { data: data.data, meta: data.meta };
    },
  });
}

export function useTelegramBot(id: number | null) {
  return useQuery({
    queryKey: ['integrations', 'telegram', 'detail', id],
    queryFn: async () => {
      if (!id) return null;

      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 300));
        return getMockTelegramBot(id) ?? null;
      }

      const { data } = await api.get<{ success: boolean; data: TelegramBot }>(
        `/admin/integrations/telegram/${id}`
      );
      return data.data;
    },
    enabled: !!id,
  });
}

export function useUpdateTelegramBot() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ id, ...dto }: UpdateTelegramBotDto & { id: number }) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        const bot = getMockTelegramBot(id);
        return {
          ...bot,
          ...dto,
          is_configured: dto.bot_token ? true : bot?.is_configured,
          updated_at: new Date().toISOString(),
        } as TelegramBot;
      }

      const { data } = await api.put<{ success: boolean; data: TelegramBot }>(
        `/admin/integrations/telegram/${id}`,
        dto
      );
      return data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['integrations', 'telegram'] });
    },
  });
}

export function useResetTelegramBot() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (id: number) => {
      const { data } = await api.post<{ success: boolean; data: TelegramBot }>(
        `/admin/integrations/telegram/${id}/reset`
      );
      return data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['integrations', 'telegram'] });
    },
  });
}
