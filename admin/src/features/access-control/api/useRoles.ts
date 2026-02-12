import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type { Role, RoleUser, CreateRoleDto, UpdateRoleDto, ListParams, PaginatedResponse } from '../types';
import { getMockRoles, getMockRole } from '../mocks';

// Флаг для использования mock данных
const USE_MOCK = false;

export function useRoles(params: ListParams) {
  return useQuery({
    queryKey: ['access', 'roles', 'list', params],
    queryFn: async () => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 400));
        return getMockRoles(params);
      }

      const { data } = await api.get<{ success: boolean } & PaginatedResponse<Role>>(
        '/admin/access/roles',
        { params }
      );
      return { data: data.data, meta: data.meta };
    },
  });
}

export function useRole(id: number | null) {
  return useQuery({
    queryKey: ['access', 'roles', 'detail', id],
    queryFn: async () => {
      if (!id) return null;

      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 300));
        return getMockRole(id) ?? null;
      }

      const { data } = await api.get<{ success: boolean; data: Role }>(
        `/admin/access/roles/${id}`
      );
      return data.data;
    },
    enabled: !!id,
  });
}

export function useCreateRole() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (dto: CreateRoleDto) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        return {
          id: Date.now(),
          name: dto.name,
          guard_name: dto.guard_name ?? 'web',
          tenant_id: dto.tenant_id ?? null,
          tenant: null,
          permissions: [],
          permissions_count: dto.permissions?.length ?? 0,
          users: [],
          users_count: dto.users?.length ?? 0,
          created_at: new Date().toISOString(),
        } as Role;
      }

      const { data } = await api.post<{ success: boolean; data: Role }>(
        '/admin/access/roles',
        dto
      );
      return data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['access', 'roles'] });
    },
  });
}

export function useUpdateRole() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ id, ...dto }: UpdateRoleDto & { id: number }) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        const role = getMockRole(id);
        return { ...role, ...dto } as Role;
      }

      const { data } = await api.put<{ success: boolean; data: Role }>(
        `/admin/access/roles/${id}`,
        dto
      );
      return data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['access', 'roles'] });
    },
  });
}

export function useDeleteRole() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (id: number) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 300));
        return;
      }

      await api.delete(`/admin/access/roles/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['access', 'roles'] });
    },
  });
}

// Получить доступных пользователей для назначения роли
export function useAvailableUsers(tenantId?: number | null) {
  return useQuery({
    queryKey: ['access', 'roles', 'available-users', tenantId],
    queryFn: async () => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 100));
        return [] as RoleUser[];
      }

      const { data } = await api.get<{ success: boolean; data: RoleUser[] }>(
        '/admin/access/roles/available-users',
        { params: { tenant_id: tenantId } }
      );
      return data.data;
    },
  });
}
