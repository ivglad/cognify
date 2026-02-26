// Telegram Bot
export interface TelegramBot {
  id: number;
  tenant_id: number;
  tenant?: { id: number; name: string };
  bot_username: string | null;
  is_active: boolean;
  is_configured: boolean;
  last_error_at: string | null;
  last_error_message: string | null;
  updated_at: string;
}

export interface UpdateTelegramBotDto {
  bot_token?: string;
  bot_username?: string;
  is_active?: boolean;
}

// LLM Routing Profile
export interface LlmRoutingProfile {
  id: number;
  model_name: string;
  provider_type: 'default' | 'proxy';
  provider: 'yandex' | 'proxy';
  base_url: string | null;
  priority: number;
  is_enabled: boolean;
  is_system: boolean;
  proxy_model?: {
    status: 'available' | 'unavailable' | 'unknown';
    metadata?: { owned_by?: string };
    last_seen_at: string | null;
  };
  requests_count: number;
  tokens_count: number;
}

export interface CreateLlmProfileDto {
  model_name: string;
  priority: number;
}

export interface UpdateLlmProfileDto {
  model_name?: string;
  priority?: number;
  is_enabled?: boolean;
}

export interface LlmSystemSettings {
  context_token_limit: number;
  history_token_limit: number;
}

export interface DemoLimits {
  max_users: number;
  max_documents: number;
  max_storage_mb: number;
  max_document_size_mb: number;
  max_requests_per_day: number;
  max_tokens_per_day: number;
  max_stt_seconds_per_day: number;
}

export interface DemoSettings {
  is_enabled: boolean;
  api_key_set: boolean;
  api_key_hint: string | null;
  days: number;
  cooldown_hours: number;
  throttle_per_hour: number;
  throttle_per_day: number;
  limits: DemoLimits;
  manager_emails: string[];
}

export interface UpdateDemoSettingsDto {
  is_enabled?: boolean;
  api_key?: string;
  days?: number;
  cooldown_hours?: number;
  throttle_per_hour?: number;
  throttle_per_day?: number;
  limits?: Partial<DemoLimits>;
  manager_emails?: string[];
}

export interface UpdateDemoRequestDto {
  name?: string;
  company?: string;
  phone?: string;
  source?: string;
  expires_at?: string;
}

export interface CreateDemoRequestDto {
  name: string;
  email: string;
  phone?: string;
  company?: string;
  source?: string;
  limits?: Partial<DemoLimits>;
}

export interface DemoRequestItem {
  id: number;
  email_normalized: string;
  name: string;
  company: string | null;
  phone_normalized: string | null;
  source: string;
  status: 'pending' | 'sent' | 'rejected' | 'failed';
  reason: string | null;
  email_error: string | null;
  temp_password: string | null;
  ip_address: string | null;
  processed_at: string | null;
  cooldown_until: string | null;
  created_at: string;
  tenant: { id: number; name: string; slug: string; is_active: boolean; access_status: string; limits_json: DemoLimits | null; access_expires_at: string | null } | null;
  user: { id: number; name: string; email: string } | null;
}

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
