export { AIChatPanel } from './components/AIChatPanel';
export { default as aiChatReducer } from './store/aiChatSlice';
export {
  openChat,
  openChatWithMessage,
  closeChat,
  setOpen,
  selectAIChatOpen,
  sendMessage,
  loadChatHistory,
  clearChatHistory
} from './store/aiChatSlice';
export type { Message, ChatSession } from './types';
