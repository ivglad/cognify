import type { User, Role, PaginatedResponse, UsersListParams } from '../types';

// Mock роли
export const mockRoles: Role[] = [
  { id: 1, name: 'admin' },
  { id: 2, name: 'manager' },
  { id: 3, name: 'user' },
  { id: 4, name: 'viewer' },
];

// Mock пользователи
export const mockUsers: User[] = [
  {
    id: 1,
    name: 'Александр Петров',
    email: 'alex@acme.com',
    tenant_id: 1,
    tenant: { id: 1, name: 'Acme Corp', slug: 'acme-corp' },
    is_super_admin: false,
    is_org_admin: true,
    is_approved: true,
    telegram_id: '123456789',
    telegram_data: { username: 'alexpetrov', first_name: 'Александр', language_code: 'ru' },
    roles: [{ id: 1, name: 'admin' }],
    permissions: [],
    email_verified_at: '2024-01-20T10:00:00Z',
    created_at: '2024-01-15T08:00:00Z',
  },
  {
    id: 2,
    name: 'Мария Иванова',
    email: 'maria@acme.com',
    tenant_id: 1,
    tenant: { id: 1, name: 'Acme Corp', slug: 'acme-corp' },
    is_super_admin: false,
    is_org_admin: false,
    is_approved: true,
    telegram_id: null,
    telegram_data: null,
    roles: [{ id: 2, name: 'manager' }],
    permissions: [],
    email_verified_at: '2024-02-10T14:30:00Z',
    created_at: '2024-02-05T09:00:00Z',
  },
  {
    id: 3,
    name: 'Дмитрий Сидоров',
    email: 'dmitry@techstart.io',
    tenant_id: 2,
    tenant: { id: 2, name: 'TechStart', slug: 'techstart' },
    is_super_admin: false,
    is_org_admin: false,
    is_approved: false,
    telegram_id: '987654321',
    telegram_data: { username: 'dmitrysid', first_name: 'Дмитрий', language_code: 'ru' },
    roles: [{ id: 3, name: 'user' }],
    permissions: [],
    email_verified_at: null,
    created_at: '2024-03-01T11:00:00Z',
  },
  {
    id: 4,
    name: 'Елена Козлова',
    email: 'elena@techstart.io',
    tenant_id: 2,
    tenant: { id: 2, name: 'TechStart', slug: 'techstart' },
    is_super_admin: false,
    is_org_admin: true,
    is_approved: true,
    telegram_id: null,
    telegram_data: null,
    roles: [{ id: 1, name: 'admin' }, { id: 2, name: 'manager' }],
    permissions: [],
    email_verified_at: '2024-03-05T16:00:00Z',
    created_at: '2024-03-02T10:00:00Z',
  },
  {
    id: 5,
    name: 'Иван Новиков',
    email: 'ivan@globaltech.ru',
    tenant_id: 3,
    tenant: { id: 3, name: 'GlobalTech', slug: 'globaltech' },
    is_super_admin: false,
    is_org_admin: false,
    is_approved: true,
    telegram_id: '555666777',
    telegram_data: { username: 'ivannov', first_name: 'Иван', language_code: 'ru' },
    roles: [{ id: 4, name: 'viewer' }],
    permissions: [],
    email_verified_at: '2024-03-10T09:00:00Z',
    created_at: '2024-03-08T14:00:00Z',
  },
  {
    id: 6,
    name: 'Ольга Смирнова',
    email: 'olga@acme.com',
    tenant_id: 1,
    tenant: { id: 1, name: 'Acme Corp', slug: 'acme-corp' },
    is_super_admin: false,
    is_org_admin: false,
    is_approved: true,
    telegram_id: null,
    telegram_data: null,
    roles: [{ id: 3, name: 'user' }],
    permissions: [],
    email_verified_at: '2024-03-15T12:00:00Z',
    created_at: '2024-03-12T08:30:00Z',
  },
  {
    id: 7,
    name: 'Сергей Волков',
    email: 'sergey@techstart.io',
    tenant_id: 2,
    tenant: { id: 2, name: 'TechStart', slug: 'techstart' },
    is_super_admin: false,
    is_org_admin: false,
    is_approved: false,
    telegram_id: '111222333',
    telegram_data: { username: 'sergeyv', first_name: 'Сергей', language_code: 'en' },
    roles: [{ id: 3, name: 'user' }],
    permissions: [],
    email_verified_at: null,
    created_at: '2024-03-20T15:00:00Z',
  },
  {
    id: 8,
    name: 'Анна Белова',
    email: 'anna@globaltech.ru',
    tenant_id: 3,
    tenant: { id: 3, name: 'GlobalTech', slug: 'globaltech' },
    is_super_admin: false,
    is_org_admin: false,
    is_approved: true,
    telegram_id: null,
    telegram_data: null,
    roles: [{ id: 2, name: 'manager' }],
    permissions: [],
    email_verified_at: '2024-03-25T10:00:00Z',
    created_at: '2024-03-22T09:00:00Z',
  },
];

// Получить список пользователей с фильтрацией и пагинацией
export function getMockUsers(params: UsersListParams): PaginatedResponse<User> {
  let filtered = [...mockUsers];

  // Фильтр по tenant_id
  if (params.tenant_id) {
    filtered = filtered.filter((u) => u.tenant_id === params.tenant_id);
  }

  // Поиск
  if (params.search) {
    const search = params.search.toLowerCase();
    filtered = filtered.filter(
      (u) =>
        u.name.toLowerCase().includes(search) ||
        u.email.toLowerCase().includes(search)
    );
  }

  // Сортировка
  if (params.sort) {
    const desc = params.sort.startsWith('-');
    const field = desc ? params.sort.slice(1) : params.sort;
    filtered.sort((a, b) => {
      const aVal = a[field as keyof User];
      const bVal = b[field as keyof User];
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

// Получить пользователя по ID
export function getMockUser(id: number): User | undefined {
  return mockUsers.find((u) => u.id === id);
}

// Получить роли для назначения
export function getMockRoles(_tenantId?: number): Role[] {
  return mockRoles;
}
