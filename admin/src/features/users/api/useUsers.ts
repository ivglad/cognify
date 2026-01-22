import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type {
  User,
  Role,
  CreateUserDto,
  UpdateUserDto,
  UsersListParams,
  PaginatedResponse,
} from '../types';
import { getMockUsers, getMockUser, getMockRoles } from '../mocks';

// Флаг для использования mock данных
const USE_MOCK = false;

// Получить список пользователей
export function useUsers(params: UsersListParams) {
  return useQuery({
    queryKey: ['users', 'list', params],
    queryFn: async () => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 300));
        return getMockUsers(params);
      }
      const response = await api.get<{ success: boolean } & PaginatedResponse<User>>('/admin/users', { params });
      return { data: response.data.data, meta: response.data.meta };
    },
  });
}

// Получить пользователя по ID
export function useUser(id: number) {
  return useQuery({
    queryKey: ['users', id],
    queryFn: async () => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 200));
        return getMockUser(id);
      }
      const response = await api.get<{ success: boolean; data: User }>(`/admin/users/${id}`);
      return response.data.data;
    },
    enabled: !!id,
  });
}

// Получить доступные роли
export function useAvailableRoles(tenantId?: number) {
  return useQuery({
    queryKey: ['users', 'roles', tenantId],
    queryFn: async () => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 100));
        return getMockRoles(tenantId);
      }
      const response = await api.get<{ success: boolean; data: Role[] }>('/admin/users/roles', {
        params: { tenant_id: tenantId },
      });
      return response.data.data;
    },
  });
}

// Создать пользователя
export function useCreateUser() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: CreateUserDto) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        return { id: Date.now(), ...data } as unknown as User;
      }
      const response = await api.post<{ success: boolean; data: User }>('/admin/users', data);
      return response.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users', 'list'] });
    },
  });
}

// Обновить пользователя
export function useUpdateUser() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ id, ...data }: UpdateUserDto & { id: number }) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        return { id, ...data } as unknown as User;
      }
      const response = await api.put<{ success: boolean; data: User }>(`/admin/users/${id}`, data);
      return response.data.data;
    },
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ['users', 'list'] });
      queryClient.invalidateQueries({ queryKey: ['users', variables.id] });
    },
  });
}

// Удалить пользователя
export function useDeleteUser() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (id: number) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 300));
        return;
      }
      await api.delete(`/admin/users/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users', 'list'] });
    },
  });
}

// Обновить статус одобрения пользователя
export function useUpdateApproval() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ id, is_approved }: { id: number; is_approved: boolean }) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 200));
        return { id, is_approved };
      }
      const response = await api.patch<{ success: boolean; data: User }>(`/admin/users/${id}`, { is_approved });
      return response.data.data;
    },
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ['users', 'list'] });
      queryClient.invalidateQueries({ queryKey: ['users', variables.id] });
    },
  });
}
