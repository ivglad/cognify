import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type {
  LlmRoutingProfile,
  CreateLlmProfileDto,
  UpdateLlmProfileDto,
  ListParams,
  PaginatedResponse,
  LlmSystemSettings,
} from '../types';
import { getMockLlmProfiles, getMockLlmProfile } from '../mocks';

// Флаг для использования mock данных
const USE_MOCK = false;

// Тип для доступной модели
interface AvailableModel {
  name: string;
  label: string;
  provider: string | null;
  is_system: boolean;
}

interface AvailableModelsResponse {
  proxy: AvailableModel[];
  system: AvailableModel[];
}

// Получить список доступных моделей для выпадающего списка
export function useAvailableModels() {
  return useQuery({
    queryKey: ['integrations', 'llm', 'available-models'],
    queryFn: async () => {
      const { data } = await api.get<{ success: boolean; data: AvailableModelsResponse }>(
        '/admin/integrations/llm/available-models'
      );
      return data.data;
    },
  });
}

export function useLlmProfiles(params: ListParams) {
  return useQuery({
    queryKey: ['integrations', 'llm', 'list', params],
    queryFn: async () => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 400));
        return getMockLlmProfiles(params);
      }

      const { data } = await api.get<{ success: boolean } & PaginatedResponse<LlmRoutingProfile>>(
        '/admin/integrations/llm',
        { params }
      );
      return { data: data.data, meta: data.meta };
    },
  });
}

export function useLlmProfile(id: number | null) {
  return useQuery({
    queryKey: ['integrations', 'llm', 'detail', id],
    queryFn: async () => {
      if (!id) return null;

      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 300));
        return getMockLlmProfile(id) ?? null;
      }

      const { data } = await api.get<{ success: boolean; data: LlmRoutingProfile }>(
        `/admin/integrations/llm/${id}`
      );
      return data.data;
    },
    enabled: !!id,
  });
}

export function useCreateLlmProfile() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (dto: CreateLlmProfileDto) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        return {
          id: Date.now(),
          ...dto,
          provider_type: 'proxy',
          provider: 'proxy',
          base_url: null,
          is_enabled: true,
          is_system: false,
          proxy_model: {
            status: 'unknown',
            metadata: {},
            last_seen_at: null,
          },
          requests_count: 0,
          tokens_count: 0,
        } as LlmRoutingProfile;
      }

      const { data } = await api.post<{ success: boolean; data: LlmRoutingProfile }>(
        '/admin/integrations/llm',
        dto
      );
      return data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['integrations', 'llm'] });
    },
  });
}

export function useUpdateLlmProfile() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ id, ...dto }: UpdateLlmProfileDto & { id: number }) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        const profile = getMockLlmProfile(id);
        return { ...profile, ...dto } as LlmRoutingProfile;
      }

      const { data } = await api.put<{ success: boolean; data: LlmRoutingProfile }>(
        `/admin/integrations/llm/${id}`,
        dto
      );
      return data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['integrations', 'llm'] });
    },
  });
}

export function useDeleteLlmProfile() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (id: number) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 300));
        return;
      }

      await api.delete(`/admin/integrations/llm/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['integrations', 'llm'] });
    },
  });
}

// Получить системные настройки
export function useLlmSystemSettings() {
  return useQuery({
    queryKey: ['integrations', 'llm', 'system-settings'],
    queryFn: async () => {
      const { data } = await api.get<{ success: boolean; data: LlmSystemSettings }>(
        '/admin/integrations/llm/system-settings'
      );
      return data.data;
    },
  });
}

// Обновить системные настройки
export function useUpdateLlmSystemSettings() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (settings: LlmSystemSettings) => {
      const { data } = await api.post<{ success: boolean; data: LlmSystemSettings }>(
        '/admin/integrations/llm/system-settings',
        settings
      );
      return data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['integrations', 'llm', 'system-settings'] });
    },
  });
}
