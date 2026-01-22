import { useEffect, useRef } from 'react';
import { Trash2, X, User, Calendar } from 'lucide-react';
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';
import { Button } from '@/components/ui/button';
import { ScrollArea } from '@/components/ui/scroll-area';
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { ChatMessageBubble } from './ChatMessageBubble';
import type { Chat } from '../types';

interface ChatViewSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  chat: Chat | null | undefined;
  isLoading?: boolean;
  onDelete?: () => void;
  isDeleting?: boolean;
}

export function ChatViewSheet({
  open,
  onOpenChange,
  chat,
  isLoading = false,
  onDelete,
  isDeleting = false,
}: ChatViewSheetProps) {
  const scrollRef = useRef<HTMLDivElement>(null);

  // Скролл вниз при открытии или изменении сообщений
  useEffect(() => {
    if (open && chat?.messages && scrollRef.current) {
      setTimeout(() => {
        scrollRef.current?.scrollTo({
          top: scrollRef.current.scrollHeight,
          behavior: 'smooth',
        });
      }, 100);
    }
  }, [open, chat?.messages]);

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="glass-panel border-white/10 bg-dark-900/95 backdrop-blur-xl w-full sm:max-w-2xl flex flex-col p-0 [&>button]:hidden">
        {/* Header */}
        <SheetHeader className="px-6 py-4 border-b border-white/10 flex-shrink-0">
          <div className="flex items-start justify-between gap-4">
            <div className="flex-1 min-w-0">
              <SheetTitle className="text-white text-xl truncate">
                {chat?.title || 'Загрузка...'}
              </SheetTitle>
              {chat && (
                <div className="flex flex-wrap items-center gap-4 mt-2 text-sm text-slate-400">
                  <div className="flex items-center gap-1.5">
                    <User className="w-4 h-4" />
                    <span>{chat.user.name}</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Calendar className="w-4 h-4" />
                    <span>
                      {new Date(chat.created_at).toLocaleDateString('ru-RU', {
                        day: '2-digit',
                        month: 'long',
                        year: 'numeric',
                      })}
                    </span>
                  </div>
                </div>
              )}
            </div>
            <div className="flex items-center gap-2 flex-shrink-0">
              {onDelete && (
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={onDelete}
                      disabled={isDeleting}
                      className="text-red-400 hover:text-red-300 hover:bg-red-500/10"
                    >
                      <Trash2 className="w-5 h-5" />
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent>Удалить чат</TooltipContent>
                </Tooltip>
              )}
              <Button
                variant="ghost"
                size="icon"
                onClick={() => onOpenChange(false)}
                className="text-slate-400 hover:text-white hover:bg-white/10"
              >
                <X className="w-5 h-5" />
              </Button>
            </div>
          </div>
        </SheetHeader>

        {/* Messages */}
        <ScrollArea className="flex-1 px-6" ref={scrollRef}>
          <div className="py-6 space-y-6">
            {isLoading ? (
              // Скелетон загрузки
              Array.from({ length: 3 }).map((_, index) => (
                <div key={index} className="space-y-3">
                  <div className="flex justify-end">
                    <div className="w-2/3 h-16 bg-white/5 rounded-2xl animate-pulse" />
                  </div>
                  <div className="flex justify-start">
                    <div className="w-3/4 h-24 bg-white/5 rounded-2xl animate-pulse" />
                  </div>
                </div>
              ))
            ) : chat?.messages && chat.messages.length > 0 ? (
              chat.messages.map((message) => (
                <ChatMessageBubble key={message.id} message={message} />
              ))
            ) : (
              <div className="text-center text-slate-500 py-12">
                Нет сообщений
              </div>
            )}
          </div>
        </ScrollArea>

        {/* Footer info */}
        {chat && (
          <div className="px-6 py-3 border-t border-white/10 flex-shrink-0">
            <p className="text-xs text-slate-500 text-center">
              {chat.messages_count} сообщений • Последнее:{' '}
              {new Date(chat.last_message_at).toLocaleString('ru-RU')}
            </p>
          </div>
        )}
      </SheetContent>
    </Sheet>
  );
}
