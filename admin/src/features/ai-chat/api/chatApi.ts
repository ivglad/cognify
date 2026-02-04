import { api } from '@/lib/api';
import type { Message } from '../types';

export interface SendMessageRequest {
  message: string;
  message_type?: 'text' | 'voice';
  document_ids?: number[];
  metadata?: Record<string, any>;
}

export interface ChatHistoryResponse {
  id: number;
  user_id: number;
  user_message: string;
  bot_response: string;
  message_type: string;
  metadata: Record<string, any>;
  created_at: string;
  updated_at: string;
}

export interface GetHistoryParams {
  limit?: number;
  offset?: number;
}

export const chatApi = {
  // Отправить сообщение и получить ответ
  sendMessage: async (data: SendMessageRequest): Promise<ChatHistoryResponse> => {
    const response = await api.post<{ data: ChatHistoryResponse }>('/chat/send-message', data);
    return response.data.data;
  },

  // Получить историю чата
  getHistory: async (params?: GetHistoryParams): Promise<ChatHistoryResponse[]> => {
    const response = await api.get<{ data: ChatHistoryResponse[] }>('/chat/history', { params });
    return response.data.data;
  },

  // Получить контекст чата (последние N сообщений)
  getContext: async (messagesCount: number = 10): Promise<ChatHistoryResponse[]> => {
    const response = await api.get<{ data: ChatHistoryResponse[] }>('/chat/context', {
      params: { messages_count: messagesCount }
    });
    return response.data.data;
  },

  // Очистить историю чата
  clearHistory: async (): Promise<void> => {
    await api.delete('/chat/history');
  },
};

// Преобразование ChatHistoryResponse в Message для UI
export const mapChatHistoryToMessages = (history: ChatHistoryResponse[]): Message[] => {
  const messages: Message[] = [];
  
  history.forEach((item) => {
    // Добавляем сообщение пользователя
    messages.push({
      id: `${item.id}-user`,
      role: 'user',
      content: item.user_message,
      timestamp: new Date(item.created_at),
    });
    
    // Добавляем ответ бота
    if (item.bot_response) {
      messages.push({
        id: `${item.id}-assistant`,
        role: 'assistant',
        content: item.bot_response,
        timestamp: new Date(item.created_at),
      });
    }
  });
  
  return messages;
};
