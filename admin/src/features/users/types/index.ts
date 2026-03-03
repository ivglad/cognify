// Роль пользователя
export interface Role {
  id: number;
  name: string;
  tenant_id?: number | null;
  tenant_name?: string | null;
}

// Данные из Telegram
export interface TelegramData {
  username?: string;
  first_name?: string;
  last_name?: string;
  language_code?: string;
}

// Тенант (организация)
export interface Tenant {
  id: number;
  name: string;
  slug: string;
}

// Пользователь
export interface User {
  id: number;
  name: string;
  email: string;
  tenant_id: number | null;
  tenant?: Tenant | null;
  is_super_admin: boolean;
  is_org_admin: boolean;
  is_approved: boolean;
  telegram_id: string | null;
  telegram_data: TelegramData | null;
  roles: Role[];
  permissions: string[];
  email_verified_at: string | null;
  created_at: string;
}

// DTO для создания пользователя
export interface CreateUserDto {
  name: string;
  email: string;
  password: string;
  tenant_id?: number | null;
  roles?: number[];
  permissions?: number[];
  is_approved?: boolean;
  is_super_admin?: boolean;
}

// DTO для обновления пользователя
export interface UpdateUserDto {
  name?: string;
  email?: string;
  password?: string;
  tenant_id?: number | null;
  roles?: number[];
  permissions?: number[];
  is_approved?: boolean;
  is_super_admin?: boolean;
}

// Параметры списка пользователей
export interface UsersListParams {
  page?: number;
  per_page?: number;
  search?: string;
  sort?: string;
  tenant_id?: number;
}

// Пагинированный ответ
export interface PaginatedResponse<T> {
  data: T[];
  meta: {
    current_page: number;
    last_page: number;
    per_page: number;
    total: number;
  };
}
