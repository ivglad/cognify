export type AccessType = 'regular' | 'demo';

export type AccessStatus = 'active' | 'expired' | 'blocked';

export type TenantLimits = Record<string, number>;

export interface Organization {
  id: number;
  name: string;
  slug: string;
  is_active: boolean;
  users_count: number;
  access_type: AccessType;
  access_status: AccessStatus;
  access_expires_at: string | null;
  limits_json: TenantLimits | null;
  external_source: string | null;
  external_request_id: string | null;
  created_at: string;
  updated_at?: string;
}

export interface CreateOrganizationDto {
  name: string;
  slug: string;
  is_active: boolean;
  access_type?: AccessType;
  access_status?: AccessStatus;
  access_expires_at?: string | null;
  limits_json?: TenantLimits | null;
  external_source?: string | null;
  external_request_id?: string | null;
}

export interface UpdateOrganizationDto extends CreateOrganizationDto {}

export interface OrganizationsListParams {
  page?: number;
  per_page?: number;
  search?: string;
  sort?: string;
  access_type?: AccessType;
  access_status?: AccessStatus;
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
