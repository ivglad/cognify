// Тип сообщения
export type MessageType = 'text' | 'voice' | 'rag' | 'error';

// Пользователь чата
export interface ChatUser {
  id: number;
  name: string;
  email?: string;
  tenant?: {
    id: number;
    name: string;
  };
}

// Контекст документа (для RAG)
export interface ChatContext {
  document_id?: number;
  document_name?: string;
  chunk_text?: string;
}

// Метаданные сообщения
export interface ChatMessageMetadata {
  contexts?: ChatContext[];
  duration?: number;
  audio_path?: string;
  transcription?: string;
  transcription_success?: boolean;
}

// Сообщение чата (соответствует chat_history в БД)
export interface ChatMessage {
  id: number;
  user_id: number;
  tenant_id: number;
  user_message: string;
  bot_response: string;
  message_type: MessageType;
  metadata: ChatMessageMetadata | null;
  created_at: string;
}

// Виртуальный чат (группировка сообщений на frontend)
export interface Chat {
  id: string; // Виртуальный ID: `${user_id}_${first_message_date}`
  user_id: number;
  tenant_id: number;
  user: ChatUser;
  title: string; // Первое сообщение (truncated)
  messages_count: number;
  last_message_at: string;
  created_at: string;
  messages: ChatMessage[];
}

// Параметры списка чатов
export interface ChatsListParams {
  page?: number;
  per_page?: number;
  search?: string;
  sort?: string;
  user_id?: number;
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
