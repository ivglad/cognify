import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type { Permission, CreatePermissionDto, UpdatePermissionDto, ListParams, PaginatedResponse } from '../types';
import { getMockPermissions, getMockPermission, getMockAvailablePermissions } from '../mocks';

// Флаг для использования mock данных
const USE_MOCK = false;

export function usePermissions(params: ListParams) {
  return useQuery({
    queryKey: ['access', 'permissions', 'list', params],
    queryFn: async () => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 400));
        return getMockPermissions(params);
      }

      const { data } = await api.get<{ success: boolean } & PaginatedResponse<Permission>>(
        '/admin/access/permissions',
        { params }
      );
      return { data: data.data, meta: data.meta };
    },
  });
}

export function usePermission(id: number | null) {
  return useQuery({
    queryKey: ['access', 'permissions', 'detail', id],
    queryFn: async () => {
      if (!id) return null;

      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 300));
        return getMockPermission(id) ?? null;
      }

      const { data } = await api.get<{ success: boolean; data: Permission }>(
        `/admin/access/permissions/${id}`
      );
      return data.data;
    },
    enabled: !!id,
  });
}

export function useAvailablePermissions(tenantId?: number | null) {
  return useQuery({
    queryKey: ['access', 'permissions', 'available', tenantId],
    queryFn: async () => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 300));
        return getMockAvailablePermissions(tenantId);
      }

      const { data } = await api.get<{ success: boolean; data: Permission[] }>(
        '/admin/access/permissions',
        { params: { tenant_id: tenantId, per_page: 100 } }
      );
      return data.data;
    },
  });
}

export function useCreatePermission() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (dto: CreatePermissionDto) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        return {
          id: Date.now(),
          name: dto.name,
          guard_name: dto.guard_name ?? 'web',
          tenant_id: dto.tenant_id ?? null,
          tenant: null,
          created_at: new Date().toISOString(),
        } as Permission;
      }

      const { data } = await api.post<{ success: boolean; data: Permission }>(
        '/admin/access/permissions',
        dto
      );
      return data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['access', 'permissions'] });
    },
  });
}

export function useUpdatePermission() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ id, ...dto }: UpdatePermissionDto & { id: number }) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        const perm = getMockPermission(id);
        return { ...perm, ...dto } as Permission;
      }

      const { data } = await api.put<{ success: boolean; data: Permission }>(
        `/admin/access/permissions/${id}`,
        dto
      );
      return data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['access', 'permissions'] });
    },
  });
}

export function useDeletePermission() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (id: number) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 300));
        return;
      }

      await api.delete(`/admin/access/permissions/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['access', 'permissions'] });
    },
  });
}
