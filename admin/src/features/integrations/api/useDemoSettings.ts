import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type { DemoSettings, UpdateDemoSettingsDto, DemoRequestItem, CreateDemoRequestDto, UpdateDemoRequestDto } from '../types';

interface DemoRequestsMeta {
  current_page: number;
  last_page: number;
  total: number;
  per_page: number;
}

const QUERY_KEY = ['integrations', 'demo-settings'] as const;

export function useDemoSettings() {
  return useQuery({
    queryKey: QUERY_KEY,
    queryFn: async () => {
      const { data } = await api.get<{ success: boolean; data: DemoSettings }>(
        '/admin/integrations/demo-settings'
      );
      return data.data;
    },
  });
}

export function useUpdateDemoSettings() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (dto: UpdateDemoSettingsDto) => {
      const { data } = await api.put<{ success: boolean; data: DemoSettings }>(
        '/admin/integrations/demo-settings',
        dto
      );
      return data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: QUERY_KEY });
    },
  });
}

export function useCreateDemoRequest() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (dto: CreateDemoRequestDto) => {
      const { data } = await api.post<{ success: boolean; data: { request_id: number; demo_expires_at: string } }>(
        '/admin/integrations/demo-requests',
        dto
      );
      return data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['integrations', 'demo-requests'] });
    },
  });
}

export function useUpdateDemoLimits() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ id, limits }: { id: number; limits: Record<string, number> }) => {
      const { data } = await api.put<{ success: boolean; data: { request_id: number; limits: Record<string, number> } }>(
        `/admin/integrations/demo-requests/${id}/limits`,
        { limits }
      );
      return data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['integrations', 'demo-requests'] });
    },
  });
}

export function useUpdateDemoRequest() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ id, ...dto }: { id: number } & UpdateDemoRequestDto) => {
      const { data } = await api.put<{ success: boolean; data: DemoRequestItem }>(
        `/admin/integrations/demo-requests/${id}`,
        dto
      );
      return data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['integrations', 'demo-requests'] });
    },
  });
}

export function useDeleteDemoRequest() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (id: number) => {
      await api.delete(`/admin/integrations/demo-requests/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['integrations', 'demo-requests'] });
    },
  });
}

export function useUnblockDemoRequest() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (id: number) => {
      const { data } = await api.put<{ success: boolean; data: DemoRequestItem }>(
        `/admin/integrations/demo-requests/${id}/unblock`
      );
      return data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['integrations', 'demo-requests'] });
    },
  });
}

export function useForceDeleteDemoRequest() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (id: number) => {
      await api.delete(`/admin/integrations/demo-requests/${id}/force`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['integrations', 'demo-requests'] });
    },
  });
}

export function useDemoRequests(page = 1) {
  return useQuery({
    queryKey: ['integrations', 'demo-requests', page],
    queryFn: async () => {
      const { data } = await api.get<{
        success: boolean;
        data: DemoRequestItem[];
        meta: DemoRequestsMeta;
      }>('/admin/integrations/demo-requests', { params: { page, per_page: 20 } });
      return data;
    },
  });
}
