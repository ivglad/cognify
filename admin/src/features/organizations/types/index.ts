export interface Organization {
  id: number;
  name: string;
  slug: string;
  is_active: boolean;
  users_count: number;
  created_at: string;
}

export interface CreateOrganizationDto {
  name: string;
  slug: string;
  is_active: boolean;
}

export interface UpdateOrganizationDto extends CreateOrganizationDto {}

export interface OrganizationsListParams {
  page?: number;
  per_page?: number;
  search?: string;
  sort?: string;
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
