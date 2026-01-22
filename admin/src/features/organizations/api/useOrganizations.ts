import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type {
  Organization,
  CreateOrganizationDto,
  UpdateOrganizationDto,
  OrganizationsListParams,
  PaginatedResponse,
} from '../types';
import { getMockOrganizations, getMockOrganization } from '../mocks';

// Флаг для использования mock данных
const USE_MOCK = false;

export function useOrganizations(params: OrganizationsListParams) {
  return useQuery({
    queryKey: ['organizations', 'list', params],
    queryFn: async () => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 400));
        return getMockOrganizations(params);
      }

      const { data } = await api.get<{ success: boolean } & PaginatedResponse<Organization>>(
        '/admin/tenants',
        { params }
      );
      return { data: data.data, meta: data.meta };
    },
  });
}

export function useOrganization(id: number | null) {
  return useQuery({
    queryKey: ['organizations', 'detail', id],
    queryFn: async () => {
      if (!id) return null;

      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 300));
        return getMockOrganization(id) ?? null;
      }

      const { data } = await api.get<{ success: boolean; data: Organization }>(
        `/admin/tenants/${id}`
      );
      return data.data;
    },
    enabled: !!id,
  });
}

export function useCreateOrganization() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (dto: CreateOrganizationDto) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        return { id: Date.now(), ...dto, users_count: 0, created_at: new Date().toISOString() };
      }

      const { data } = await api.post<{ success: boolean; data: Organization }>(
        '/admin/tenants',
        dto
      );
      return data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['organizations'] });
    },
  });
}

export function useUpdateOrganization() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ id, ...dto }: UpdateOrganizationDto & { id: number }) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        return { id, ...dto, users_count: 0, created_at: new Date().toISOString() };
      }

      const { data } = await api.put<{ success: boolean; data: Organization }>(
        `/admin/tenants/${id}`,
        dto
      );
      return data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['organizations'] });
    },
  });
}

export function useDeleteOrganization() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (id: number) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 300));
        return;
      }

      await api.delete(`/admin/tenants/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['organizations'] });
    },
  });
}
