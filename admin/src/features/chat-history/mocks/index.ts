import type { ChatMessage, Chat, PaginatedResponse, ChatsListParams } from '../types';

// Mock сообщения (соответствуют структуре chat_history в БД)
export const mockChatMessages: ChatMessage[] = [
  // Чат 1: Пользователь Александр - вопросы по RAG
  {
    id: 1,
    user_id: 1,
    tenant_id: 1,
    user_message: 'Как работает RAG система?',
    bot_response: 'RAG (Retrieval-Augmented Generation) — это архитектура, которая объединяет поиск релевантных документов с генерацией ответов. Система сначала находит подходящие фрагменты из базы знаний, а затем использует их как контекст для LLM.',
    message_type: 'rag',
    metadata: {
      contexts: [
        { document_id: 1, document_name: 'RAG Guide.pdf', chunk_text: 'RAG combines retrieval and generation...' }
      ]
    },
    created_at: '2024-01-20T10:00:00Z',
  },
  {
    id: 2,
    user_id: 1,
    tenant_id: 1,
    user_message: 'А как настроить индексацию документов?',
    bot_response: 'Для настройки индексации документов необходимо:\n1. Загрузить документы через админ-панель\n2. Дождаться обработки RAG-пайплайном\n3. Проверить статус индексации в разделе "Документы"',
    message_type: 'rag',
    metadata: {
      contexts: [
        { document_id: 2, document_name: 'Admin Manual.pdf', chunk_text: 'Document indexing process...' }
      ]
    },
    created_at: '2024-01-20T10:05:00Z',
  },
  {
    id: 3,
    user_id: 1,
    tenant_id: 1,
    user_message: 'Какие форматы файлов поддерживаются?',
    bot_response: 'Система поддерживает следующие форматы: PDF, DOCX, PPTX, XLSX, HTML, Markdown, CSV, а также изображения (PNG, JPEG, TIFF, BMP, WEBP) для OCR.',
    message_type: 'text',
    metadata: null,
    created_at: '2024-01-20T10:10:00Z',
  },

  // Чат 2: Пользователь Мария - другой день
  {
    id: 4,
    user_id: 2,
    tenant_id: 1,
    user_message: 'Привет! Как добавить нового пользователя?',
    bot_response: 'Здравствуйте! Для добавления нового пользователя перейдите в раздел "Пользователи" и нажмите кнопку "Создать". Заполните обязательные поля: имя, email и пароль.',
    message_type: 'text',
    metadata: null,
    created_at: '2024-01-21T09:00:00Z',
  },
  {
    id: 5,
    user_id: 2,
    tenant_id: 1,
    user_message: 'А как назначить роль пользователю?',
    bot_response: 'При создании или редактировании пользователя вы можете выбрать роли из списка доступных. Роли определяют права доступа к различным разделам системы.',
    message_type: 'text',
    metadata: null,
    created_at: '2024-01-21T09:05:00Z',
  },

  // Чат 3: Пользователь Дмитрий - голосовое сообщение
  {
    id: 6,
    user_id: 3,
    tenant_id: 2,
    user_message: 'Расскажи про интеграцию с Telegram',
    bot_response: 'Интеграция с Telegram позволяет пользователям взаимодействовать с AI-ассистентом через мессенджер. Для настройки необходимо создать бота через @BotFather и указать токен в настройках системы.',
    message_type: 'voice',
    metadata: {
      duration: 5,
      audio_path: '2/audio/3/voice_001.ogg',
      transcription: 'Расскажи про интеграцию с Telegram',
      transcription_success: true,
      contexts: []
    },
    created_at: '2024-01-22T14:00:00Z',
  },

  // Чат 4: Пользователь Александр - новый день (новая сессия)
  {
    id: 7,
    user_id: 1,
    tenant_id: 1,
    user_message: 'Как посмотреть статистику использования?',
    bot_response: 'Статистика использования доступна на главной странице (Dashboard). Там отображаются: количество сообщений, активные пользователи, загруженные документы и другие метрики.',
    message_type: 'text',
    metadata: null,
    created_at: '2024-01-25T11:00:00Z',
  },
  {
    id: 8,
    user_id: 1,
    tenant_id: 1,
    user_message: 'А можно экспортировать данные?',
    bot_response: 'В текущей версии экспорт данных доступен через API. В будущих обновлениях планируется добавить кнопку экспорта в интерфейсе.',
    message_type: 'text',
    metadata: null,
    created_at: '2024-01-25T11:05:00Z',
  },

  // Чат 5: Ошибка
  {
    id: 9,
    user_id: 4,
    tenant_id: 2,
    user_message: 'Что такое квантовые вычисления?',
    bot_response: '',
    message_type: 'error',
    metadata: null,
    created_at: '2024-01-26T16:00:00Z',
  },
];

// Mock пользователи
const mockUsers: Record<number, { id: number; name: string; email: string; tenant: { id: number; name: string } }> = {
  1: { id: 1, name: 'Александр Петров', email: 'alex@acme.com', tenant: { id: 1, name: 'Acme Corp' } },
  2: { id: 2, name: 'Мария Иванова', email: 'maria@acme.com', tenant: { id: 1, name: 'Acme Corp' } },
  3: { id: 3, name: 'Дмитрий Сидоров', email: 'dmitry@techstart.io', tenant: { id: 2, name: 'TechStart' } },
  4: { id: 4, name: 'Елена Козлова', email: 'elena@techstart.io', tenant: { id: 2, name: 'TechStart' } },
};

// Группировка сообщений в виртуальные чаты
// Логика: новый чат если прошло > 30 минут между сообщениями одного пользователя
function groupMessagesIntoChats(messages: ChatMessage[]): Chat[] {
  const SESSION_GAP_MS = 30 * 60 * 1000; // 30 минут
  const chatMap = new Map<string, Chat>();

  // Сортируем по user_id и времени
  const sorted = [...messages].sort((a, b) => {
    if (a.user_id !== b.user_id) return a.user_id - b.user_id;
    return new Date(a.created_at).getTime() - new Date(b.created_at).getTime();
  });

  let currentChatKey: string | null = null;
  let lastMessageTime: number | null = null;

  for (const msg of sorted) {
    const msgTime = new Date(msg.created_at).getTime();
    const user = mockUsers[msg.user_id];

    // Определяем, нужно ли создать новый чат
    const needNewChat =
      currentChatKey === null ||
      !currentChatKey.startsWith(`${msg.user_id}_`) ||
      (lastMessageTime && msgTime - lastMessageTime > SESSION_GAP_MS);

    if (needNewChat) {
      // Создаём новый чат
      const chatId = `${msg.user_id}_${msg.created_at}`;
      currentChatKey = chatId;

      chatMap.set(chatId, {
        id: chatId,
        user_id: msg.user_id,
        tenant_id: msg.tenant_id,
        user: user || { id: msg.user_id, name: `User ${msg.user_id}`, email: '' },
        title: msg.user_message.slice(0, 100),
        messages_count: 1,
        last_message_at: msg.created_at,
        created_at: msg.created_at,
        messages: [msg],
      });
    } else {
      // Добавляем в существующий чат
      const chat = chatMap.get(currentChatKey as string)!;
      chat.messages.push(msg);
      chat.messages_count = chat.messages.length;
      chat.last_message_at = msg.created_at;
    }

    lastMessageTime = msgTime;
  }

  return Array.from(chatMap.values());
}

// Получить список чатов с фильтрацией и пагинацией
export function getMockChats(params: ChatsListParams): PaginatedResponse<Omit<Chat, 'messages'>> {
  const allChats = groupMessagesIntoChats(mockChatMessages);

  let filtered = [...allChats];

  // Фильтр по tenant_id
  if (params.tenant_id) {
    filtered = filtered.filter((c) => c.tenant_id === params.tenant_id);
  }

  // Фильтр по user_id
  if (params.user_id) {
    filtered = filtered.filter((c) => c.user_id === params.user_id);
  }

  // Поиск
  if (params.search) {
    const search = params.search.toLowerCase();
    filtered = filtered.filter(
      (c) =>
        c.user.name.toLowerCase().includes(search) ||
        c.title.toLowerCase().includes(search)
    );
  }

  // Сортировка (по умолчанию -last_message_at)
  const sortField = params.sort?.replace(/^-/, '') || 'last_message_at';
  const sortDesc = !params.sort || params.sort.startsWith('-');

  filtered.sort((a, b) => {
    const aVal = a[sortField as keyof Chat];
    const bVal = b[sortField as keyof Chat];
    if (typeof aVal === 'string' && typeof bVal === 'string') {
      return sortDesc ? bVal.localeCompare(aVal) : aVal.localeCompare(bVal);
    }
    return 0;
  });

  // Пагинация
  const page = params.page || 1;
  const perPage = params.per_page || 10;
  const start = (page - 1) * perPage;
  const end = start + perPage;

  // Убираем messages из ответа списка (они загружаются отдельно)
  const paginated = filtered.slice(start, end).map(({ messages, ...chat }) => chat);

  return {
    data: paginated,
    meta: {
      current_page: page,
      last_page: Math.ceil(filtered.length / perPage),
      per_page: perPage,
      total: filtered.length,
    },
  };
}

// Получить чат по ID с сообщениями
export function getMockChat(chatId: string): Chat | undefined {
  const allChats = groupMessagesIntoChats(mockChatMessages);
  return allChats.find((c) => c.id === chatId);
}

// Удалить чат (mock - просто возвращаем успех)
export function deleteMockChat(_chatId: string): boolean {
  return true;
}
