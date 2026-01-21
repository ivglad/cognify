// Role
export interface Role {
  id: number;
  name: string;
  guard_name: string;
  tenant_id: number | null;
  tenant?: { id: number; name: string } | null;
  permissions: Permission[];
  permissions_count: number;
  created_at: string;
}

export interface CreateRoleDto {
  name: string;
  guard_name?: string;
  tenant_id?: number | null;
  permissions?: number[];
}

export interface UpdateRoleDto extends Partial<CreateRoleDto> {}

// Permission
export interface Permission {
  id: number;
  name: string;
  guard_name: string;
  tenant_id: number | null;
  tenant?: { id: number; name: string } | null;
  created_at: string;
}

export interface CreatePermissionDto {
  name: string;
  guard_name?: string;
  tenant_id?: number | null;
}

export interface UpdatePermissionDto extends Partial<CreatePermissionDto> {}

// Общие типы
export interface ListParams {
  page?: number;
  per_page?: number;
  search?: string;
  sort?: string;
  tenant_id?: number;
}

export interface PaginatedResponse<T> {
  data: T[];
  meta: {
    current_page: number;
    last_page: number;
    per_page: number;
    total: number;
  };
}
