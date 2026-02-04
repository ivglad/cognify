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
