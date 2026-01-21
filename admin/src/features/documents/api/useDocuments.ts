import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type {
  Document,
  Role,
  UploadDocumentDto,
  UpdateDocumentDto,
  DocumentsListParams,
  PaginatedResponse,
} from '../types';
import { getMockDocuments, getMockDocument, getMockRoles } from '../mocks';

// Флаг для использования mock данных
const USE_MOCK = true;

// Получить список документов
export function useDocuments(params: DocumentsListParams) {
  return useQuery({
    queryKey: ['documents', 'list', params],
    queryFn: async () => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 300));
        return getMockDocuments(params);
      }
      const response = await api.get<{ data: PaginatedResponse<Document> }>('/api/admin/documents', { params });
      return response.data.data;
    },
  });
}

// Получить документ по ID
export function useDocument(id: number) {
  return useQuery({
    queryKey: ['documents', id],
    queryFn: async () => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 200));
        return getMockDocument(id);
      }
      const response = await api.get<{ data: Document }>(`/api/admin/documents/${id}`);
      return response.data.data;
    },
    enabled: !!id,
  });
}

// Получить доступные роли
export function useAvailableRoles() {
  return useQuery({
    queryKey: ['documents', 'roles'],
    queryFn: async () => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 100));
        return getMockRoles();
      }
      const response = await api.get<{ data: Role[] }>('/api/admin/roles');
      return response.data.data;
    },
  });
}

// Загрузить документ
export function useUploadDocument() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: UploadDocumentDto) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 1000));
        return {
          id: Date.now(),
          name: data.name || data.file.name,
          rag_status: 'queued',
        } as unknown as Document;
      }
      const formData = new FormData();
      formData.append('file', data.file);
      if (data.name) formData.append('name', data.name);
      if (data.tenant_id) formData.append('tenant_id', data.tenant_id.toString());
      if (data.roles) {
        data.roles.forEach((roleId) => formData.append('roles[]', roleId.toString()));
      }
      if (data.permissions) {
        data.permissions.forEach((permId) => formData.append('permissions[]', permId.toString()));
      }
      const response = await api.post<{ data: Document }>('/api/admin/documents', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      return response.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents', 'list'] });
    },
  });
}

// Обновить документ
export function useUpdateDocument() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ id, ...data }: UpdateDocumentDto & { id: number }) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 500));
        return { id, ...data } as unknown as Document;
      }
      const response = await api.put<{ data: Document }>(`/api/admin/documents/${id}`, data);
      return response.data.data;
    },
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ['documents', 'list'] });
      queryClient.invalidateQueries({ queryKey: ['documents', variables.id] });
    },
  });
}

// Удалить документ
export function useDeleteDocument() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (id: number) => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 300));
        return;
      }
      await api.delete(`/api/admin/documents/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents', 'list'] });
    },
  });
}
