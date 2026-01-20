# 04. Chat History Implementation Plan

## Обзор
Просмотр истории взаимодействия пользователей с AI. Read-only + bulk delete.

---

## Компоненты

### Структура
```
ChatHistoryPage
├── PageHeader (title + filters)
├── FiltersBar
│   ├── UserSelect
│   ├── MessageTypeSelect
│   ├── DateRangePicker
│   └── TenantSelect (Super Admin)
├── DataTable
│   └── Columns: Пользователь, Сообщение, Ответ, Тип, Дата
├── Pagination
└── BulkActions (Delete selected)

ChatDetailSheet
├── UserInfo
├── UserMessage (+ AudioPlayer if voice)
├── BotResponse
└── Metadata
```

### Файлы
| Файл | Описание |
|------|----------|
| `features/chat-history/ChatHistoryPage.tsx` | Список |
| `features/chat-history/api/useChatHistory.ts` | Query hooks |
| `features/chat-history/components/ChatHistoryTable.tsx` | Таблица |
| `features/chat-history/components/ChatDetailSheet.tsx` | Детали сообщения |
| `features/chat-history/components/AudioPlayer.tsx` | Плеер для voice |
| `features/chat-history/components/MessageTypeBadge.tsx` | Badge по типу |

---

## API

```tsx
export function useChatHistory(params: ChatHistoryParams) {
  return useQuery({
    queryKey: ['chat-history', 'list', params],
    queryFn: () => api.get('/admin/chat-histories', { params }),
  });
}

export function useChatMessage(id: number) {
  return useQuery({
    queryKey: ['chat-history', id],
    queryFn: () => api.get(`/admin/chat-histories/${id}`),
  });
}

export function useDeleteChatMessages() {
  return useMutation({
    mutationFn: (ids: number[]) => api.delete('/admin/chat-histories', { data: { ids } }),
  });
}
```

---

## Таблица (колонки)

| Колонка | Тип | Описание |
|---------|-----|----------|
| Checkbox | | Для bulk select |
| Пользователь | user.name (searchable) | Avatar + Name |
| Сообщение | user_message (limit 50) | 🎤 prefix для voice |
| Ответ | bot_response (limit 50) | |
| Тип | message_type (badge) | text/voice/rag/error |
| Дата | created_at (sortable) | |

### Message Type Badge (из mockup)
```tsx
const badgeColors = {
  text: 'bg-green-500/10 text-green-400 border-green-500/20',
  voice: 'bg-blue-500/10 text-blue-400 border-blue-500/20',
  rag: 'bg-green-500/10 text-green-400 border-green-500/20',
  error: 'bg-red-500/10 text-red-400 border-red-500/20',
};
```

---

## Voice Message Details

### AudioPlayer
```tsx
// Если message_type === 'voice' → показать плеер
<audio controls src={message.audio_url} className="w-full" />

// Показать транскрипцию
<p className="text-slate-400">{message.metadata?.transcription || message.user_message}</p>

// Показать длительность
<span className="text-xs">{message.metadata?.duration} сек.</span>
```

---

## Filters

```tsx
interface ChatHistoryFilters {
  user_id?: number;
  message_type?: 'text' | 'voice' | 'rag';
  date_from?: string;
  date_to?: string;
  tenant_id?: number; // Super Admin only
}
```

### URL Sync
```tsx
// Фильтры синхронизируются с URL для deep linking
// ?user_id=10&message_type=voice
useSearchParams() + useEffect
```
