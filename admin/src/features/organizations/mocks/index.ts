import type { Organization, PaginatedResponse } from '../types';

const mockOrganizations: Organization[] = [
  {
    id: 1,
    name: 'Acme Corporation',
    slug: 'acme-corp',
    is_active: true,
    users_count: 24,
    access_type: 'regular',
    access_status: 'active',
    access_expires_at: null,
    limits_json: null,
    external_source: null,
    external_request_id: null,
    created_at: '2024-01-15T10:30:00Z',
  },
  {
    id: 2,
    name: 'TechStart Inc',
    slug: 'techstart',
    is_active: true,
    users_count: 12,
    access_type: 'demo',
    access_status: 'active',
    access_expires_at: '2026-02-21T14:45:00Z',
    limits_json: {
      max_users: 1,
      max_documents: 3,
      max_chat_requests_per_day: 20,
    },
    external_source: 'landing_form',
    external_request_id: '1024',
    created_at: '2024-02-20T14:45:00Z',
  },
  {
    id: 3,
    name: 'Global Solutions',
    slug: 'global-solutions',
    is_active: false,
    users_count: 8,
    access_type: 'demo',
    access_status: 'expired',
    access_expires_at: '2026-02-10T09:15:00Z',
    limits_json: {
      max_users: 1,
      max_documents: 3,
      max_chat_requests_per_day: 20,
    },
    external_source: 'partner_form',
    external_request_id: '2048',
    created_at: '2024-03-10T09:15:00Z',
  },
  {
    id: 4,
    name: 'Digital Dynamics',
    slug: 'digital-dynamics',
    is_active: true,
    users_count: 31,
    access_type: 'regular',
    access_status: 'active',
    access_expires_at: null,
    limits_json: null,
    external_source: null,
    external_request_id: null,
    created_at: '2024-04-05T16:20:00Z',
  },
  {
    id: 5,
    name: 'Innovation Labs',
    slug: 'innovation-labs',
    is_active: true,
    users_count: 7,
    access_type: 'demo',
    access_status: 'blocked',
    access_expires_at: '2026-02-19T11:00:00Z',
    limits_json: {
      max_users: 1,
      max_documents: 3,
      max_chat_requests_per_day: 20,
    },
    external_source: 'external_form',
    external_request_id: '4096',
    created_at: '2024-05-12T11:00:00Z',
  },
];

export function getMockOrganizations(params: {
  page?: number;
  per_page?: number;
  search?: string;
  sort?: string;
}): PaginatedResponse<Organization> {
  const { page = 1, per_page = 15, search = '', sort = '-created_at' } = params;

  // Фильтрация по поиску
  let filtered = mockOrganizations.filter(
    (org) =>
      org.name.toLowerCase().includes(search.toLowerCase()) ||
      org.slug.toLowerCase().includes(search.toLowerCase())
  );

  // Сортировка
  const sortField = sort.replace(/^-/, '') as keyof Organization;
  const sortDir = sort.startsWith('-') ? -1 : 1;

  filtered = [...filtered].sort((a, b) => {
    const aVal = a[sortField];
    const bVal = b[sortField];
    if (typeof aVal === 'string' && typeof bVal === 'string') {
      return aVal.localeCompare(bVal) * sortDir;
    }
    if (typeof aVal === 'number' && typeof bVal === 'number') {
      return (aVal - bVal) * sortDir;
    }
    return 0;
  });

  // Пагинация
  const total = filtered.length;
  const start = (page - 1) * per_page;
  const data = filtered.slice(start, start + per_page);

  return {
    data,
    meta: {
      current_page: page,
      last_page: Math.ceil(total / per_page),
      per_page,
      total,
    },
  };
}

export function getMockOrganization(id: number): Organization | undefined {
  return mockOrganizations.find((org) => org.id === id);
}
