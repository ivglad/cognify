import { Mic, FileText, AlertCircle } from 'lucide-react';
import Markdown from 'react-markdown';
import { cn } from '@/lib/utils';
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import type { ChatMessage, MessageType, ChatContext } from '../types';

interface ChatMessageBubbleProps {
  message: ChatMessage;
}

// Конфигурация типов сообщений
const messageTypeConfig: Record<MessageType, { icon: React.ReactNode; label: string; color: string }> = {
  text: { icon: null, label: 'Текст', color: '' },
  voice: { icon: <Mic className="w-3 h-3" />, label: 'Голосовое', color: 'text-blue-400' },
  rag: { icon: <FileText className="w-3 h-3" />, label: 'RAG', color: 'text-green-400' },
  error: { icon: <AlertCircle className="w-3 h-3" />, label: 'Ошибка', color: 'text-red-400' },
};

// Дедупликация документов по document_id
function deduplicateContexts(contexts: ChatContext[]): ChatContext[] {
  const seen = new Map<number, ChatContext>();
  for (const ctx of contexts) {
    if (ctx.document_id && !seen.has(ctx.document_id)) {
      seen.set(ctx.document_id, ctx);
    }
  }
  return Array.from(seen.values());
}

export function ChatMessageBubble({ message }: ChatMessageBubbleProps) {
  const typeConfig = messageTypeConfig[message.message_type];
  const contexts = message.metadata?.contexts ? deduplicateContexts(message.metadata.contexts) : [];
  const hasContexts = contexts.length > 0;
  const isVoice = message.message_type === 'voice';
  const isError = message.message_type === 'error';

  return (
    <div className="space-y-3">
      {/* Сообщение пользователя */}
      <div className="flex justify-end">
        <div className="max-w-[80%] space-y-2">
          {/* Тип сообщения */}
          {(isVoice || message.message_type === 'rag') && (
            <div className={cn('flex items-center gap-1 text-xs justify-end', typeConfig.color)}>
              {typeConfig.icon}
              <span>{typeConfig.label}</span>
            </div>
          )}
          
          {/* Bubble пользователя */}
          <div className="bg-primary-500/20 border border-primary-500/30 rounded-2xl rounded-tr-sm px-4 py-3">
            <p className="text-white whitespace-pre-wrap">{message.user_message}</p>
            
            {/* Для голосовых — показываем транскрипцию если есть */}
            {isVoice && message.metadata?.transcription && message.metadata.transcription !== message.user_message && (
              <p className="text-slate-400 text-sm mt-2 italic">
                Транскрипция: {message.metadata.transcription}
              </p>
            )}
            
            {/* Длительность голосового */}
            {isVoice && message.metadata?.duration && (
              <p className="text-slate-500 text-xs mt-1">
                🎤 {message.metadata.duration} сек.
              </p>
            )}
          </div>
          
          {/* Время */}
          <p className="text-slate-500 text-xs text-right">
            {new Date(message.created_at).toLocaleTimeString('ru-RU', {
              hour: '2-digit',
              minute: '2-digit',
            })}
          </p>
        </div>
      </div>

      {/* Ответ бота */}
      <div className="flex justify-start">
        <div className="max-w-[80%] space-y-2">
          {/* Bubble бота */}
          <div className={cn(
            'rounded-2xl rounded-tl-sm px-4 py-3',
            isError 
              ? 'bg-red-500/10 border border-red-500/30' 
              : 'bg-white/5 border border-white/10'
          )}>
            {isError ? (
              <div className="flex items-center gap-2 text-red-400">
                <AlertCircle className="w-4 h-4" />
                <span>Не удалось получить ответ</span>
              </div>
            ) : (
              <div className="text-slate-300 prose prose-invert prose-sm max-w-none prose-p:my-1 prose-ul:my-1 prose-ol:my-1 prose-li:my-0.5">
                <Markdown>{message.bot_response}</Markdown>
              </div>
            )}
          </div>

          {/* Использованные документы (дедуплицированные) */}
          {hasContexts && (
            <div className="flex flex-wrap gap-2">
              {contexts.map((ctx) => (
                <Tooltip key={ctx.document_id}>
                  <TooltipTrigger asChild>
                    <div className="flex items-center gap-1.5 px-2 py-1 rounded-lg bg-green-500/10 border border-green-500/20 text-green-400 text-xs cursor-help">
                      <FileText className="w-3 h-3" />
                      <span className="truncate max-w-[150px]">{ctx.document_name || `Документ ${ctx.document_id}`}</span>
                    </div>
                  </TooltipTrigger>
                  <TooltipContent side="top" className="max-w-sm">
                    <p className="text-xs whitespace-pre-wrap">{ctx.chunk_text}</p>
                  </TooltipContent>
                </Tooltip>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
