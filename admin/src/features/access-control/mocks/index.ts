import type { Role, Permission, ListParams, PaginatedResponse } from '../types';

// Mock Permissions
const mockPermissions: Permission[] = [
  { id: 1, name: 'user.view', guard_name: 'web', tenant_id: null, tenant: null, created_at: '2024-01-01T00:00:00Z' },
  { id: 2, name: 'user.create', guard_name: 'web', tenant_id: null, tenant: null, created_at: '2024-01-01T00:00:00Z' },
  { id: 3, name: 'user.update', guard_name: 'web', tenant_id: null, tenant: null, created_at: '2024-01-01T00:00:00Z' },
  { id: 4, name: 'user.delete', guard_name: 'web', tenant_id: null, tenant: null, created_at: '2024-01-01T00:00:00Z' },
  { id: 5, name: 'document.view', guard_name: 'web', tenant_id: null, tenant: null, created_at: '2024-01-01T00:00:00Z' },
  { id: 6, name: 'document.create', guard_name: 'web', tenant_id: null, tenant: null, created_at: '2024-01-01T00:00:00Z' },
  { id: 7, name: 'document.update', guard_name: 'web', tenant_id: null, tenant: null, created_at: '2024-01-01T00:00:00Z' },
  { id: 8, name: 'document.delete', guard_name: 'web', tenant_id: null, tenant: null, created_at: '2024-01-01T00:00:00Z' },
  { id: 9, name: 'chat.view', guard_name: 'web', tenant_id: null, tenant: null, created_at: '2024-01-01T00:00:00Z' },
  { id: 10, name: 'chat.delete', guard_name: 'web', tenant_id: null, tenant: null, created_at: '2024-01-01T00:00:00Z' },
  { id: 11, name: 'integration.manage', guard_name: 'web', tenant_id: null, tenant: null, created_at: '2024-01-01T00:00:00Z' },
  { id: 12, name: 'role.manage', guard_name: 'web', tenant_id: null, tenant: null, created_at: '2024-01-01T00:00:00Z' },
  { id: 13, name: 'reports.view', guard_name: 'web', tenant_id: 1, tenant: { id: 1, name: 'Acme Corporation' }, created_at: '2024-01-15T00:00:00Z' },
  { id: 14, name: 'reports.export', guard_name: 'web', tenant_id: 1, tenant: { id: 1, name: 'Acme Corporation' }, created_at: '2024-01-15T00:00:00Z' },
];

// Mock Roles
const mockRoles: Role[] = [
  {
    id: 1,
    name: 'admin',
    guard_name: 'web',
    tenant_id: null,
    tenant: null,
    permissions: mockPermissions.slice(0, 12),
    permissions_count: 12,
    created_at: '2024-01-01T00:00:00Z',
  },
  {
    id: 2,
    name: 'manager',
    guard_name: 'web',
    tenant_id: null,
    tenant: null,
    permissions: mockPermissions.slice(0, 8),
    permissions_count: 8,
    created_at: '2024-01-05T00:00:00Z',
  },
  {
    id: 3,
    name: 'viewer',
    guard_name: 'web',
    tenant_id: null,
    tenant: null,
    permissions: [mockPermissions[0], mockPermissions[4], mockPermissions[8]],
    permissions_count: 3,
    created_at: '2024-01-10T00:00:00Z',
  },
  {
    id: 4,
    name: 'content_manager',
    guard_name: 'web',
    tenant_id: 1,
    tenant: { id: 1, name: 'Acme Corporation' },
    permissions: mockPermissions.slice(4, 8),
    permissions_count: 4,
    created_at: '2024-01-15T00:00:00Z',
  },
  {
    id: 5,
    name: 'analyst',
    guard_name: 'web',
    tenant_id: 1,
    tenant: { id: 1, name: 'Acme Corporation' },
    permissions: [mockPermissions[12], mockPermissions[13]],
    permissions_count: 2,
    created_at: '2024-01-20T00:00:00Z',
  },
];

export function getMockRoles(params: ListParams): PaginatedResponse<Role> {
  const { page = 1, per_page = 15, search = '', sort = '-created_at', tenant_id } = params;

  let filtered = mockRoles;

  // Фильтр по tenant_id
  if (tenant_id !== undefined) {
    filtered = filtered.filter((role) => role.tenant_id === tenant_id || role.tenant_id === null);
  }

  // Поиск
  if (search) {
    filtered = filtered.filter((role) =>
      role.name.toLowerCase().includes(search.toLowerCase())
    );
  }

  // Сортировка
  const sortField = sort.replace(/^-/, '') as keyof Role;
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

export function getMockRole(id: number): Role | undefined {
  return mockRoles.find((role) => role.id === id);
}

export function getMockPermissions(params: ListParams): PaginatedResponse<Permission> {
  const { page = 1, per_page = 15, search = '', sort = 'name', tenant_id } = params;

  let filtered = mockPermissions;

  // Фильтр по tenant_id
  if (tenant_id !== undefined) {
    filtered = filtered.filter((perm) => perm.tenant_id === tenant_id || perm.tenant_id === null);
  }

  // Поиск
  if (search) {
    filtered = filtered.filter((perm) =>
      perm.name.toLowerCase().includes(search.toLowerCase())
    );
  }

  // Сортировка
  const sortField = sort.replace(/^-/, '') as keyof Permission;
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

export function getMockPermission(id: number): Permission | undefined {
  return mockPermissions.find((perm) => perm.id === id);
}

export function getMockAvailablePermissions(tenantId?: number | null): Permission[] {
  if (tenantId === undefined || tenantId === null) {
    return mockPermissions.filter((p) => p.tenant_id === null);
  }
  return mockPermissions.filter((p) => p.tenant_id === null || p.tenant_id === tenantId);
}
