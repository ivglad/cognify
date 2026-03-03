import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type {
  Document,
  Role,
  UploadDocumentDto,
  UploadDocumentsBatchDto,
  BatchUploadResponse,
  BatchUploadStatusResponse,
  UpdateDocumentDto,
  DocumentsListParams,
  PaginatedResponse,
} from '../types';
import { getMockDocuments, getMockDocument, getMockRoles } from '../mocks';

// Флаг для использования mock данных
const USE_MOCK = false;

// Статусы документов, которые находятся в процессе обработки
const PROCESSING_STATUSES = ['queued', 'converted', 'chunked', 'embedded', 'retrying'];
const LIVE_REFETCH_INTERVAL_MS = 2000;
const IDLE_REFETCH_INTERVAL_MS = 15000;

// Получить список документов
export function useDocuments(params: DocumentsListParams) {
  return useQuery({
    queryKey: ['documents', 'list', params],
    queryFn: async () => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 300));
        return getMockDocuments(params);
      }
      const response = await api.get<{ success: boolean } & PaginatedResponse<Document>>('/admin/documents', { params });
      return { data: response.data.data, meta: response.data.meta };
    },
    // Автообновление: 5 сек если есть документы в обработке, иначе 30 сек для новых документов
    refetchInterval: (query) => {
      const data = query.state.data;
      if (!data?.data) return IDLE_REFETCH_INTERVAL_MS;
      const hasProcessing = data.data.some((doc: Document) => 
        PROCESSING_STATUSES.includes(doc.rag_status)
      );
      return hasProcessing ? LIVE_REFETCH_INTERVAL_MS : IDLE_REFETCH_INTERVAL_MS;
    },
    refetchIntervalInBackground: true,
    refetchOnWindowFocus: true,
    refetchOnReconnect: true,
  });
}

// Массовая загрузка документов
export function useUploadDocumentsBatch() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (data: UploadDocumentsBatchDto) => {
      const formData = new FormData();

      data.files.forEach((file) => formData.append('files[]', file));
      if (data.tenant_id) formData.append('tenant_id', data.tenant_id.toString());

      if (data.roles) {
        data.roles.forEach((roleId) => formData.append('roles[]', roleId.toString()));
      }

      if (data.permissions) {
        data.permissions.forEach((permId) => formData.append('permissions[]', permId.toString()));
      }

      const response = await api.post<{ success: boolean; data: BatchUploadResponse }>('/admin/documents/batch', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });

      return response.data.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents', 'list'] });
    },
  });
}

// Получить статус массовой загрузки
export function useDocumentUploadBatchStatus(batchId?: number) {
  return useQuery({
    queryKey: ['documents', 'batch', batchId],
    queryFn: async () => {
      const response = await api.get<{ success: boolean; data: BatchUploadStatusResponse }>(`/admin/documents/batch/${batchId}`);
      return response.data.data;
    },
    enabled: Boolean(batchId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === 'processing' ? LIVE_REFETCH_INTERVAL_MS : false;
    },
    refetchIntervalInBackground: true,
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
      const response = await api.get<{ success: boolean; data: Document }>(`/admin/documents/${id}`);
      return response.data.data;
    },
    enabled: !!id,
  });
}

// Получить доступные роли
export function useAvailableRoles(tenantId?: number) {
  return useQuery({
    queryKey: ['documents', 'roles', tenantId ?? null],
    queryFn: async () => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 100));
        return getMockRoles();
      }
      const response = await api.get<{ success: boolean; data: Role[] }>('/admin/roles', {
        params: tenantId ? { tenant_id: tenantId } : undefined,
      });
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
      const response = await api.post<{ success: boolean; data: Document }>('/admin/documents', formData, {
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
      const response = await api.put<{ success: boolean; data: Document }>(`/admin/documents/${id}`, data);
      return response.data.data;
    },
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ['documents', 'list'] });
      queryClient.invalidateQueries({ queryKey: ['documents', variables.id] });
    },
  });
}

// Скачать файл документа
export async function downloadDocument(id: number, fileName: string) {
  const response = await api.get(`/admin/documents/${id}/download`, {
    responseType: 'blob',
  });

  const url = window.URL.createObjectURL(new Blob([response.data]));
  const link = document.createElement('a');
  link.href = url;
  link.setAttribute('download', fileName);
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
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
      await api.delete(`/admin/documents/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents', 'list'] });
    },
  });
}
