import { createSlice, createAsyncThunk, type PayloadAction } from '@reduxjs/toolkit';
import type { RootState } from '@/app/store';
import type { Message, ChatSession } from '../types';
import { chatApi, mapChatHistoryToMessages } from '../api/chatApi';

interface AIChatState {
  isOpen: boolean;
  currentSession: ChatSession | null;
  isLoading: boolean;
  error: string | null;
}

const initialState: AIChatState = {
  isOpen: false,
  currentSession: null,
  isLoading: false,
  error: null,
};

// Async thunks
export const openChatWithMessage = createAsyncThunk(
  'aiChat/openWithMessage',
  async (message: string | undefined, { dispatch }) => {
    // Открываем чат
    dispatch(openChat(message));

    // Если есть сообщение - отправляем его
    if (message?.trim()) {
      await dispatch(sendMessage(message));
    }
  }
);

export const sendMessage = createAsyncThunk(
  'aiChat/sendMessage',
  async (message: string, { rejectWithValue }) => {
    try {
      const response = await chatApi.sendMessage({ message, message_type: 'text' });
      return response;
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.message || 'Ошибка отправки сообщения');
    }
  }
);

export const loadChatHistory = createAsyncThunk(
  'aiChat/loadHistory',
  async (_, { rejectWithValue }) => {
    try {
      const history = await chatApi.getHistory({ limit: 50 });
      return mapChatHistoryToMessages(history);
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.message || 'Ошибка загрузки истории');
    }
  }
);

export const clearChatHistory = createAsyncThunk(
  'aiChat/clearHistory',
  async (_, { rejectWithValue }) => {
    try {
      await chatApi.clearHistory();
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.message || 'Ошибка очистки истории');
    }
  }
);

const aiChatSlice = createSlice({
  name: 'aiChat',
  initialState,
  reducers: {
    openChat: (state, action: PayloadAction<string | undefined>) => {
      state.isOpen = true;
      state.error = null;

      // Если есть начальное сообщение и нет текущей сессии
      if (action.payload && !state.currentSession) {
        state.currentSession = {
          id: Date.now().toString(),
          messages: [],
          createdAt: new Date(),
        };
      }
    },
    closeChat: (state) => {
      state.isOpen = false;
    },
    setOpen: (state, action: PayloadAction<boolean>) => {
      state.isOpen = action.payload;
      if (!action.payload) {
        state.error = null;
      }
    },
    addMessage: (state, action: PayloadAction<Message>) => {
      if (state.currentSession) {
        state.currentSession.messages.push(action.payload);
      }
    },
    setLoading: (state, action: PayloadAction<boolean>) => {
      state.isLoading = action.payload;
    },
    clearSession: (state) => {
      state.currentSession = null;
      state.isLoading = false;
      state.error = null;
    },
    setError: (state, action: PayloadAction<string | null>) => {
      state.error = action.payload;
    },
  },
  extraReducers: (builder) => {
    // sendMessage
    builder.addCase(sendMessage.pending, (state, action) => {
      state.isLoading = true;
      state.error = null;

      // Оптимистичное обновление: сразу показываем сообщение пользователя
      if (!state.currentSession) {
        state.currentSession = {
          id: Date.now().toString(),
          messages: [],
          createdAt: new Date(),
        };
      }

      // Добавляем временное сообщение пользователя
      state.currentSession.messages.push({
        id: `temp-${Date.now()}`,
        role: 'user',
        content: action.meta.arg, // message из аргумента thunk
        timestamp: new Date(),
      });
    });
    builder.addCase(sendMessage.fulfilled, (state, action) => {
      state.isLoading = false;

      if (!state.currentSession) {
        state.currentSession = {
          id: Date.now().toString(),
          messages: [],
          createdAt: new Date(),
        };
      }

      // Удаляем временное сообщение пользователя
      state.currentSession.messages = state.currentSession.messages.filter(
        msg => !msg.id.startsWith('temp-')
      );

      // Добавляем реальное сообщение пользователя
      state.currentSession.messages.push({
        id: `${action.payload.id}-user`,
        role: 'user',
        content: action.payload.user_message,
        timestamp: new Date(action.payload.created_at),
      });

      // Добавляем ответ бота
      if (action.payload.bot_response) {
        state.currentSession.messages.push({
          id: `${action.payload.id}-assistant`,
          role: 'assistant',
          content: action.payload.bot_response,
          timestamp: new Date(action.payload.created_at),
        });
      }
    });
    builder.addCase(sendMessage.rejected, (state, action) => {
      state.isLoading = false;
      state.error = action.payload as string;

      // Удаляем временное сообщение при ошибке
      if (state.currentSession) {
        state.currentSession.messages = state.currentSession.messages.filter(
          msg => !msg.id.startsWith('temp-')
        );
      }
    });

    // loadChatHistory
    builder.addCase(loadChatHistory.pending, (state) => {
      state.isLoading = true;
      state.error = null;
    });
    builder.addCase(loadChatHistory.fulfilled, (state, action) => {
      state.isLoading = false;

      if (action.payload.length > 0) {
        state.currentSession = {
          id: Date.now().toString(),
          messages: action.payload,
          createdAt: new Date(),
        };
      }
    });
    builder.addCase(loadChatHistory.rejected, (state, action) => {
      state.isLoading = false;
      state.error = action.payload as string;
    });

    // clearChatHistory
    builder.addCase(clearChatHistory.fulfilled, (state) => {
      state.currentSession = null;
      state.error = null;
    });
    builder.addCase(clearChatHistory.rejected, (state, action) => {
      state.error = action.payload as string;
    });
  },
});

export const { openChat, closeChat, setOpen, addMessage, setLoading, clearSession, setError } = aiChatSlice.actions;

export const selectAIChatOpen = (state: RootState) => (state.aiChat as AIChatState).isOpen;
export const selectCurrentSession = (state: RootState) => (state.aiChat as AIChatState).currentSession;
export const selectAIChatLoading = (state: RootState) => (state.aiChat as AIChatState).isLoading;
export const selectAIChatError = (state: RootState) => (state.aiChat as AIChatState).error;

export default aiChatSlice.reducer;
