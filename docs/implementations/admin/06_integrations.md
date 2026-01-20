# 06. Integrations Implementation Plan

## Обзор
Управление внешними интеграциями: Telegram боты и LLM модели.
Две вложенные страницы под `/integrations/*`.

---

## Роутинг

```tsx
<Route path="/integrations">
  <Route path="telegram" element={<TelegramBotsPage />} />
  <Route path="llm" element={<LlmModelsPage />} />
</Route>
```

---

# 1. Telegram Bots

## Компоненты
```
TelegramBotsPage
├── PageHeader (title)
├── DataTable
│   └── Columns: Организация*, Username, Токен, Активен, Ошибка, Обновлён
└── EditSheet (inline edit)

* Организация visible только для Super Admin
```

### Файлы
| Файл | Описание |
|------|----------|
| `features/integrations/telegram/TelegramBotsPage.tsx` | Страница |
| `features/integrations/telegram/api/useTelegramBots.ts` | Hooks |
| `features/integrations/telegram/components/TelegramBotEditSheet.tsx` | Форма |

## API
```tsx
export function useTelegramBots(tenantId?: number) {
  return useQuery({
    queryKey: ['integrations', 'telegram', tenantId],
    queryFn: () => api.get('/admin/integrations/telegram', { params: { tenant_id: tenantId } }),
  });
}

export function useUpdateTelegramBot() {
  return useMutation({
    mutationFn: ({ id, data }) => api.put(`/admin/integrations/telegram/${id}`, data),
  });
}
```

## Таблица

| Колонка | Тип | Примечание |
|---------|-----|------------|
| Организация | tenant.name | Super Admin only |
| Username | @bot_username | placeholder: "Не настроен" |
| Токен | is_configured | ✓ / ✗ icon |
| Активен | is_active | Toggle |
| Ошибка | last_error_at | datetime or "-" |
| Обновлён | updated_at | |

## Форма
| Поле | Тип | Описание |
|------|-----|----------|
| `bot_token` | PasswordInput | Скрытый токен |
| `bot_username` | Input | @username |
| `is_active` | Switch | |

---

# 2. LLM Models (Routing Profiles)

## Компоненты
```
LlmModelsPage
├── PageHeader (title + "Добавить модель" button)
├── DataTable (sortable by priority)
│   └── Columns: Модель, Провайдер, Статус, Приоритет, Активна, Запросов, Токенов, Синхронизация
└── EditSheet
```

### Файлы
| Файл | Описание |
|------|----------|
| `features/integrations/llm/LlmModelsPage.tsx` | Страница |
| `features/integrations/llm/api/useLlmProfiles.ts` | Hooks |
| `features/integrations/llm/components/LlmProfileForm.tsx` | Форма |
| `features/integrations/llm/components/ModelStatusBadge.tsx` | Badge |

## API
```tsx
export function useLlmProfiles() {
  return useQuery({
    queryKey: ['integrations', 'llm'],
    queryFn: () => api.get('/admin/integrations/llm'),
  });
}

export function useUpdateLlmProfile() { ... }
export function useCreateLlmProfile() { ... }
export function useDeleteLlmProfile() { ... }
```

## Таблица

| Колонка | Тип | Примечание |
|---------|-----|------------|
| Модель | model_name | searchable |
| Провайдер | proxyModel.metadata.owned_by | "yandex" для system |
| Статус | proxyModel.status | Badge: available/unavailable/unknown |
| Приоритет | priority | Editable number input |
| Активна | is_enabled | Toggle (disabled for system) |
| Запросов | requests_count | computed |
| Токенов | tokens_count | computed |
| Синхронизация | proxyModel.last_seen_at | datetime |
| Actions | Edit, Delete* | *Delete hidden for is_system |

### Status Badge
```tsx
const statusColors = {
  available: 'bg-green-500/10 text-green-400',
  unavailable: 'bg-red-500/10 text-red-400',
  unknown: 'bg-slate-500/10 text-slate-400',
};
```

## Форма
| Поле | Тип | Описание |
|------|-----|----------|
| `model_name` | Input/Select | Select для system (YANDEX_MODELS) |
| `priority` | NumberInput | |
| `is_enabled` | Switch | Disabled для system |
