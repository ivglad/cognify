import type { TelegramBot, LlmRoutingProfile, ListParams, PaginatedResponse } from '../types';

// Mock Telegram Bots
const mockTelegramBots: TelegramBot[] = [
  {
    id: 1,
    tenant_id: 1,
    tenant: { id: 1, name: 'Acme Corporation' },
    bot_username: 'acme_support_bot',
    is_active: true,
    is_configured: true,
    last_error_at: null,
    last_error_message: null,
    updated_at: '2024-01-20T10:00:00Z',
  },
  {
    id: 2,
    tenant_id: 2,
    tenant: { id: 2, name: 'TechStart Inc' },
    bot_username: 'techstart_bot',
    is_active: false,
    is_configured: true,
    last_error_at: '2024-01-19T15:30:00Z',
    last_error_message: 'Webhook connection failed',
    updated_at: '2024-01-19T15:30:00Z',
  },
  {
    id: 3,
    tenant_id: 3,
    tenant: { id: 3, name: 'Global Solutions' },
    bot_username: null,
    is_active: false,
    is_configured: false,
    last_error_at: null,
    last_error_message: null,
    updated_at: '2024-01-15T08:00:00Z',
  },
];

// Mock LLM Profiles
const mockLlmProfiles: LlmRoutingProfile[] = [
  {
    id: 1,
    model_name: 'yandexgpt',
    provider_type: 'default',
    provider: 'yandex',
    base_url: 'https://llm.api.cloud.yandex.net/v1',
    priority: 0,
    is_enabled: true,
    is_system: true,
    proxy_model: {
      status: 'available',
      metadata: { owned_by: 'yandex' },
      last_seen_at: '2024-01-20T12:00:00Z',
    },
    requests_count: 1250,
    tokens_count: 450000,
  },
  {
    id: 2,
    model_name: 'gpt-oss-120b',
    provider_type: 'default',
    provider: 'yandex',
    base_url: 'https://llm.api.cloud.yandex.net/v1',
    priority: 1,
    is_enabled: true,
    is_system: true,
    proxy_model: {
      status: 'available',
      metadata: { owned_by: 'yandex' },
      last_seen_at: '2024-01-20T12:00:00Z',
    },
    requests_count: 320,
    tokens_count: 125000,
  },
  {
    id: 3,
    model_name: 'gpt-4o',
    provider_type: 'proxy',
    provider: 'proxy',
    base_url: null,
    priority: 10,
    is_enabled: true,
    is_system: false,
    proxy_model: {
      status: 'available',
      metadata: { owned_by: 'openai' },
      last_seen_at: '2024-01-20T11:55:00Z',
    },
    requests_count: 85,
    tokens_count: 42000,
  },
  {
    id: 4,
    model_name: 'claude-3-sonnet',
    provider_type: 'proxy',
    provider: 'proxy',
    base_url: null,
    priority: 15,
    is_enabled: false,
    is_system: false,
    proxy_model: {
      status: 'unavailable',
      metadata: { owned_by: 'anthropic' },
      last_seen_at: '2024-01-18T09:00:00Z',
    },
    requests_count: 12,
    tokens_count: 8500,
  },
];

export function getMockTelegramBots(params: ListParams): PaginatedResponse<TelegramBot> {
  const { page = 1, per_page = 15, tenant_id } = params;

  let filtered = mockTelegramBots;

  if (tenant_id) {
    filtered = filtered.filter((bot) => bot.tenant_id === tenant_id);
  }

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

export function getMockTelegramBot(id: number): TelegramBot | undefined {
  return mockTelegramBots.find((bot) => bot.id === id);
}

export function getMockLlmProfiles(params: ListParams): PaginatedResponse<LlmRoutingProfile> {
  const { page = 1, per_page = 15, search = '', sort = 'priority' } = params;

  let filtered = mockLlmProfiles;

  if (search) {
    filtered = filtered.filter((profile) =>
      profile.model_name.toLowerCase().includes(search.toLowerCase())
    );
  }

  // Сортировка
  const sortField = sort.replace(/^-/, '') as keyof LlmRoutingProfile;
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

export function getMockLlmProfile(id: number): LlmRoutingProfile | undefined {
  return mockLlmProfiles.find((profile) => profile.id === id);
}
