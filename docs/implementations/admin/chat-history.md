# Implementation Plan: Chat History (Admin Panel)

## Обзор

Реализация модуля просмотра истории чатов в админ-панели React.
Двухуровневая структура: список чатов → просмотр сообщений чата.

---

## Этап 1: Backend API (Laravel)

### 1.1 Миграция БД

**Вариант A: Полная миграция (рекомендуется)**

```php
// database/migrations/xxxx_create_chats_table.php
Schema::create('chats', function (Blueprint $table) {
    $table->id();
    $table->foreignId('user_id')->constrained()->onDelete('cascade');
    $table->foreignId('tenant_id')->constrained()->onDelete('cascade');
    $table->string('title', 100)->nullable();
    $table->timestamp('last_message_at')->nullable();
    $table->timestamps();
    
    $table->index(['user_id', 'last_message_at']);
    $table->index(['tenant_id', 'last_message_at']);
});

// database/migrations/xxxx_add_chat_id_to_chat_history.php
Schema::table('chat_history', function (Blueprint $table) {
    $table->foreignId('chat_id')->nullable()->after('id')->constrained()->onDelete('cascade');
    $table->index('chat_id');
});
```

**Вариант B: Виртуальная группировка (без миграции)**
- Группировка на уровне Repository/Service
- Сессия = сообщения с перерывом < 30 минут

### 1.2 Модели

```php
// app/Models/Chat.php
class Chat extends Model
{
    use BelongsToTenant;
    
    protected $fillable = ['user_id', 'tenant_id', 'title', 'last_message_at'];
    
    public function user(): BelongsTo
    public function messages(): HasMany
    public function getMessagesCountAttribute(): int
}

// app/Models/ChatHistory.php (обновление)
public function chat(): BelongsTo
```

### 1.3 Admin API Controller

```php
// app/Http/Controllers/Admin/ChatController.php

class ChatController extends Controller
{
    // GET /api/admin/chats
    public function index(Request $request): JsonResponse
    
    // GET /api/admin/chats/{id}
    public function show(int $id): JsonResponse
    
    // DELETE /api/admin/chats/{id}
    public function destroy(int $id): JsonResponse
    
    // DELETE /api/admin/chats (bulk)
    public function bulkDestroy(Request $request): JsonResponse
}
```

### 1.4 Resources

```php
// app/Http/Resources/Admin/ChatResource.php
// app/Http/Resources/Admin/ChatMessageResource.php
```

### 1.5 Routes

```php
// routes/api.php
Route::prefix('admin')->middleware(['auth:sanctum', 'admin'])->group(function () {
    Route::apiResource('chats', Admin\ChatController::class)->only(['index', 'show', 'destroy']);
    Route::delete('chats', [Admin\ChatController::class, 'bulkDestroy']);
});
```

---

## Этап 2: Frontend Admin (React)

### 2.1 Структура файлов

```
src/features/chat-history/
├── ChatHistoryPage.tsx          # Основная страница
├── api/
│   ├── index.ts
│   └── useChats.ts              # React Query хуки
├── components/
│   ├── index.ts
│   ├── ChatsTable.tsx           # Таблица чатов
│   ├── ChatViewSheet.tsx        # Просмотр чата (Sheet)
│   ├── ChatMessage.tsx          # Компонент сообщения
│   ├── ChatMessageBubble.tsx    # Bubble для user/bot
│   ├── VoiceMessagePlayer.tsx   # Аудиоплеер
│   └── DeleteChatDialog.tsx     # Диалог удаления
├── mocks/
│   └── index.ts                 # Mock данные
├── types/
│   └── index.ts                 # TypeScript типы
└── index.ts
```

### 2.2 Типы

```typescript
// types/index.ts

export type MessageType = 'text' | 'voice' | 'rag' | 'error';

export interface ChatUser {
  id: number;
  name: string;
  email: string;
}

export interface Chat {
  id: number;
  user_id: number;
  tenant_id: number;
  user: ChatUser;
  title: string;
  messages_count: number;
  last_message_at: string;
  created_at: string;
}

export interface ChatContext {
  document_id: number;
  document_name: string;
  chunk_text: string;
}

export interface ChatMessageMetadata {
  contexts?: ChatContext[];
  duration?: number;
  audio_path?: string;
  transcription?: string;
  transcription_success?: boolean;
}

export interface ChatMessage {
  id: number;
  chat_id: number;
  user_message: string;
  bot_response: string;
  message_type: MessageType;
  metadata: ChatMessageMetadata;
  created_at: string;
}

export interface ChatWithMessages extends Chat {
  messages: ChatMessage[];
}
```

### 2.3 API Хуки

```typescript
// api/useChats.ts

export function useChats(params: ChatsListParams)
export function useChat(id: number)
export function useDeleteChat()
export function useBulkDeleteChats()
```

### 2.4 Компоненты

#### ChatsTable
- Колонки: user.name, title, messages_count, last_message_at
- mobileTitle: user.name
- mobileSubtitle: title
- hideOnMobile: messages_count, last_message_at
- Клик по строке → открытие ChatViewSheet

#### ChatViewSheet
- Header: название чата, имя пользователя, кнопка удаления
- Body: ScrollArea с сообщениями
- Сообщения в стиле chat bubbles

#### ChatMessage
- User message: справа, светлый фон
- Bot response: слева, темный фон
- Для voice: VoiceMessagePlayer
- Для rag: отображение contexts (документы)

#### VoiceMessagePlayer
- Аудиоплеер с waveform
- Отображение транскрипции
- Длительность

### 2.5 Стилизация

Использовать существующие glass-* классы:
- `glass-panel` для ChatViewSheet
- `glass-input` для контейнеров
- Bubbles: `bg-primary-500/20` для user, `bg-white/5` для bot

---

## Этап 3: Интеграция

### 3.1 Роутинг

```typescript
// app/routes.tsx
import { ChatHistoryPage } from '@/features/chat-history';

<Route path="/chat-history" element={<ChatHistoryPage />} />
```

### 3.2 Навигация

Уже есть в Sidebar: `/chat-history`

---

## Зависимости

### shadcn/ui компоненты (уже установлены)
- Sheet
- ScrollArea
- Table
- Badge
- Button
- AlertDialog

### Дополнительно может потребоваться
- Audio player (custom или библиотека)

---

## Порядок реализации

1. **[Frontend Mock]** Создать типы и mock данные
2. **[Frontend]** Реализовать ChatsTable
3. **[Frontend]** Реализовать ChatViewSheet с ChatMessage
4. **[Frontend]** Реализовать ChatHistoryPage
5. **[Frontend]** Добавить роут
6. **[Backend]** Миграция БД (если выбран вариант A)
7. **[Backend]** Создать модели и relationships
8. **[Backend]** Создать Admin API Controller
9. **[Backend]** Создать Resources
10. **[Backend]** Добавить routes
11. **[Integration]** Переключить с mock на реальный API

---

## Оценка времени

| Этап | Время |
|------|-------|
| Frontend (mock) | 2-3 часа |
| Backend API | 2-3 часа |
| Интеграция | 1 час |
| **Итого** | **5-7 часов** |

---

## Риски и альтернативы

1. **Миграция существующих данных**: Если много данных, миграция может занять время
   - Альтернатива: виртуальная группировка без изменения БД

2. **Аудиоплеер**: Может потребоваться кастомная реализация
   - Альтернатива: использовать native HTML5 audio

3. **Большие чаты**: Если в чате много сообщений, нужна виртуализация
   - Решение: пагинация сообщений или react-window

---

## Статус реализации

### ✅ Выполнено (Frontend)

- [x] Типы и mock данные
- [x] ChatsTable с мобильной адаптацией
- [x] ChatViewSheet с ChatMessageBubble
- [x] ChatHistoryPage
- [x] Роутинг `/chat-history`
- [x] Виртуальная группировка сообщений в чаты (на frontend)

### ⏳ TODO (Backend)

Backend API пока не реализован. Frontend работает на mock данных.

**Требуется реализовать:**

1. **Вариант A (рекомендуется)**: Полная миграция БД
   - Создать таблицу `chats`
   - Добавить `chat_id` в `chat_history`
   - Миграция существующих данных

2. **Вариант B (быстрый)**: Виртуальная группировка на backend
   - Группировка в `ChatHistoryRepository`
   - Без изменения схемы БД

3. **Admin API Controller** (`app/Http/Controllers/Admin/ChatController.php`)
   - `GET /api/admin/chats` — список чатов
   - `GET /api/admin/chats/{id}` — чат с сообщениями
   - `DELETE /api/admin/chats/{id}` — удаление чата
   - `DELETE /api/admin/chats` — массовое удаление

4. **Resources**
   - `ChatResource`
   - `ChatMessageResource`

5. **Переключение frontend на реальный API**
   - Изменить `USE_MOCK = false` в `useChats.ts`

### Примечания

- Текущая реализация frontend **обратно совместима** с существующим backend
- Filament и существующие API не затронуты
- При переключении на реальный API потребуется только изменить флаг `USE_MOCK`
