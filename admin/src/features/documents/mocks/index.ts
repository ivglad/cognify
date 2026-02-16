import type { Document, Role, PaginatedResponse, DocumentsListParams } from '../types';

// Mock роли
export const mockRoles: Role[] = [
  { id: 1, name: 'admin' },
  { id: 2, name: 'manager' },
  { id: 3, name: 'user' },
  { id: 4, name: 'viewer' },
];

// Mock документы
export const mockDocuments: Document[] = [
  {
    id: 1,
    name: 'Инструкция по работе с системой.pdf',
    file_name: 'instruction.pdf',
    user_id: 1,
    user: { id: 1, name: 'Александр Петров' },
    tenant_id: 1,
    content_hash: 'sha256_abc123',
    rag_document_id: 'uuid-1',
    rag_job_id: 'job-uuid-1',
    rag_status: 'indexed',
    rag_error: null,
    rag_indexed_at: '2024-01-20T12:00:00Z',
    roles: [{ id: 1, name: 'admin' }],
    permissions: [],
    file_url: 'https://storage.example.com/docs/instruction.pdf',
    created_at: '2024-01-15T08:00:00Z',
  },
  {
    id: 2,
    name: 'Регламент обработки данных.docx',
    file_name: 'reglament.docx',
    user_id: 2,
    user: { id: 2, name: 'Мария Иванова' },
    tenant_id: 1,
    content_hash: 'sha256_def456',
    rag_document_id: 'uuid-2',
    rag_job_id: 'job-uuid-2',
    rag_status: 'indexed',
    rag_error: null,
    rag_indexed_at: '2024-02-10T14:30:00Z',
    roles: [{ id: 1, name: 'admin' }, { id: 2, name: 'manager' }],
    permissions: [],
    file_url: 'https://storage.example.com/docs/reglament.docx',
    created_at: '2024-02-05T09:00:00Z',
  },
  {
    id: 3,
    name: 'Техническая документация API.md',
    file_name: 'api-docs.md',
    user_id: 3,
    user: { id: 3, name: 'Дмитрий Сидоров' },
    tenant_id: 2,
    content_hash: 'sha256_ghi789',
    rag_document_id: null,
    rag_job_id: 'job-uuid-3',
    rag_status: 'chunked',
    rag_error: null,
    rag_indexed_at: null,
    roles: [],
    permissions: [],
    file_url: 'https://storage.example.com/docs/api-docs.md',
    created_at: '2024-03-01T11:00:00Z',
  },
  {
    id: 4,
    name: 'Презентация продукта.pptx',
    file_name: 'presentation.pptx',
    user_id: 4,
    user: { id: 4, name: 'Елена Козлова' },
    tenant_id: 2,
    content_hash: 'sha256_jkl012',
    rag_document_id: null,
    rag_job_id: 'job-uuid-4',
    rag_status: 'error',
    rag_error: 'Не удалось извлечь текст из файла',
    rag_indexed_at: null,
    roles: [{ id: 3, name: 'user' }],
    permissions: [],
    file_url: 'https://storage.example.com/docs/presentation.pptx',
    created_at: '2024-03-02T10:00:00Z',
  },
  {
    id: 5,
    name: 'Отчёт за Q1 2024.xlsx',
    file_name: 'report-q1.xlsx',
    user_id: 5,
    user: { id: 5, name: 'Иван Новиков' },
    tenant_id: 3,
    content_hash: 'sha256_mno345',
    rag_document_id: 'uuid-5',
    rag_job_id: 'job-uuid-5',
    rag_status: 'indexed',
    rag_error: null,
    rag_indexed_at: '2024-03-10T09:00:00Z',
    roles: [{ id: 2, name: 'manager' }],
    permissions: [],
    file_url: 'https://storage.example.com/docs/report-q1.xlsx',
    created_at: '2024-03-08T14:00:00Z',
  },
  {
    id: 6,
    name: 'FAQ для пользователей.html',
    file_name: 'faq.html',
    user_id: 6,
    user: { id: 6, name: 'Ольга Смирнова' },
    tenant_id: 1,
    content_hash: 'sha256_pqr678',
    rag_document_id: null,
    rag_job_id: 'job-uuid-6',
    rag_status: 'queued',
    rag_error: null,
    rag_indexed_at: null,
    roles: [],
    permissions: [],
    file_url: 'https://storage.example.com/docs/faq.html',
    created_at: '2024-03-12T08:30:00Z',
  },
  {
    id: 7,
    name: 'Архитектура системы.png',
    file_name: 'architecture.png',
    user_id: 7,
    user: { id: 7, name: 'Сергей Волков' },
    tenant_id: 2,
    content_hash: 'sha256_stu901',
    rag_document_id: null,
    rag_job_id: 'job-uuid-7',
    rag_status: 'embedded',
    rag_error: null,
    rag_indexed_at: null,
    roles: [{ id: 1, name: 'admin' }],
    permissions: [],
    file_url: 'https://storage.example.com/docs/architecture.png',
    created_at: '2024-03-20T15:00:00Z',
  },
  {
    id: 8,
    name: 'Политика безопасности.pdf',
    file_name: 'security-policy.pdf',
    user_id: 8,
    user: { id: 8, name: 'Анна Белова' },
    tenant_id: 3,
    content_hash: 'sha256_vwx234',
    rag_document_id: 'uuid-8',
    rag_job_id: 'job-uuid-8',
    rag_status: 'indexed',
    rag_error: null,
    rag_indexed_at: '2024-03-25T10:00:00Z',
    roles: [{ id: 1, name: 'admin' }, { id: 2, name: 'manager' }],
    permissions: [],
    file_url: 'https://storage.example.com/docs/security-policy.pdf',
    created_at: '2024-03-22T09:00:00Z',
  },
];

// Получить список документов с фильтрацией и пагинацией
export function getMockDocuments(params: DocumentsListParams): PaginatedResponse<Document> {
  let filtered = [...mockDocuments];

  // Фильтр по tenant_id
  if (params.tenant_id) {
    filtered = filtered.filter((d) => d.tenant_id === params.tenant_id);
  }

  // Поиск
  if (params.search) {
    const search = params.search.toLowerCase();
    filtered = filtered.filter(
      (d) =>
        d.name.toLowerCase().includes(search) ||
        d.user.name.toLowerCase().includes(search)
    );
  }

  // Сортировка
  if (params.sort) {
    const desc = params.sort.startsWith('-');
    const field = desc ? params.sort.slice(1) : params.sort;
    filtered.sort((a, b) => {
      const aVal = a[field as keyof Document];
      const bVal = b[field as keyof Document];
      if (typeof aVal === 'string' && typeof bVal === 'string') {
        return desc ? bVal.localeCompare(aVal) : aVal.localeCompare(bVal);
      }
      return 0;
    });
  }

  // Пагинация
  const page = params.page || 1;
  const perPage = params.per_page || 10;
  const start = (page - 1) * perPage;
  const end = start + perPage;
  const paginated = filtered.slice(start, end);

  return {
    data: paginated,
    meta: {
      current_page: page,
      last_page: Math.ceil(filtered.length / perPage),
      per_page: perPage,
      total: filtered.length,
    },
  };
}

// Получить документ по ID
export function getMockDocument(id: number): Document | undefined {
  return mockDocuments.find((d) => d.id === id);
}

// Получить роли для назначения
export function getMockRoles(): Role[] {
  return mockRoles;
}
