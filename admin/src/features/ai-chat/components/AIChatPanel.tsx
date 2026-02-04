import { useState, useRef, useEffect } from 'react';
import { useAppDispatch, useAppSelector } from '@/app/store';
import {
  setOpen,
  selectAIChatOpen,
  selectCurrentSession,
  selectAIChatLoading,
  selectAIChatError,
  sendMessage,
  loadChatHistory,
  clearChatHistory
} from '../store/aiChatSlice';
import { X, ArrowRight, Loader2, Sparkles, Trash2 } from 'lucide-react';
import type { Message } from '../types';
import ReactMarkdown from 'react-markdown';
import logoEmpty from '/logo-empty.png';
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetDescription,
} from '@/components/ui/sheet';

export function AIChatPanel() {
  const dispatch = useAppDispatch();
  const isOpen = useAppSelector(selectAIChatOpen);
  const session = useAppSelector(selectCurrentSession);
  const isLoading = useAppSelector(selectAIChatLoading);
  const error = useAppSelector(selectAIChatError);
  const [input, setInput] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Загружаем историю при монтировании
  useEffect(() => {
    if (isOpen && !session) {
      dispatch(loadChatHistory());
    }
  }, [dispatch, isOpen, session]);

  // Автоскролл к последнему сообщению
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [session?.messages]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    dispatch(sendMessage(input));
    setInput('');
  };

  const handleOpenChange = (open: boolean) => {
    dispatch(setOpen(open));
  };

  const handleClearHistory = async () => {
    if (confirm('Вы уверены, что хотите очистить всю историю чата?')) {
      dispatch(clearChatHistory());
    }
  };

  return (
    <Sheet open={isOpen} onOpenChange={handleOpenChange}>
      <SheetContent
        side="right"
        hideCloseButton
        className="w-full sm:w-96 lg:w-[420px] sm:max-w-none p-0 border-l border-white/10 bg-transparent"
      >
        <div className="h-full flex flex-col glass-panel rounded-none">
          {/* Header */}
          <SheetHeader className="flex-row items-center justify-between p-4 lg:p-6 border-b border-white/5 space-y-0">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 flex items-center justify-center">
                <img src={logoEmpty} alt="Docwise+" className="w-full h-full object-contain" />
              </div>
              <div>
                <SheetTitle className="text-white font-semibold text-base">Docwise+ AI</SheetTitle>
                <SheetDescription className="text-slate-400 text-xs">Ваш AI ассистент</SheetDescription>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={handleClearHistory}
                className="w-10 h-10 rounded-full glass-input flex items-center justify-center hover:bg-white/10 text-slate-400 hover:text-red-400 transition border-white/10"
                title="Очистить историю"
              >
                <Trash2 className="w-5 h-5" />
              </button>
              <button
                onClick={() => handleOpenChange(false)}
                className="w-10 h-10 rounded-full glass-input flex items-center justify-center hover:bg-white/10 text-slate-400 hover:text-white transition border-white/10"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
          </SheetHeader>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 lg:p-6 space-y-4">
            {(!session || session.messages.length === 0) && !isLoading && !error ? (
              <div className="flex flex-col items-center justify-center h-full text-center text-slate-400">
                <Sparkles className="w-12 h-12 mb-4 text-primary-400" />
                <p className="text-lg font-medium text-white mb-2">Начните диалог с Docwise+ AI</p>
                <p className="text-sm">Задайте вопрос о ваших документах или системе</p>
              </div>
            ) : (
              <>
                {session?.messages.map((message: Message) => (
                  <div key={message.id}>
                    {message.role === 'user' ? (
                      // Сообщение пользователя - справа с плашкой и временем
                      <div className="flex justify-end">
                        <div className="min-w-[120px] max-w-[80%] rounded-2xl px-4 py-3 text-sm bg-primary-500 text-white">
                          <p>{message.content}</p>
                          <span className="text-xs mt-1 block text-primary-100">
                            {new Date(message.timestamp).toLocaleTimeString('ru-RU', {
                              hour: '2-digit',
                              minute: '2-digit',
                            })}
                          </span>
                        </div>
                      </div>
                    ) : (
                      // Сообщение бота - без плашки, на всю ширину с markdown
                      <div className="text-slate-200 text-sm leading-relaxed prose prose-invert prose-sm max-w-none">
                        <ReactMarkdown
                          components={{
                            // Кастомные стили для элементов markdown
                            p: ({ children }) => <p className="mb-2 last:mb-0">{children}</p>,
                            ul: ({ children }) => <ul className="list-disc list-inside mb-2 space-y-1">{children}</ul>,
                            ol: ({ children }) => <ol className="list-decimal list-inside mb-2 space-y-1">{children}</ol>,
                            li: ({ children }) => <li className="text-slate-200">{children}</li>,
                            code: ({ children, className }) => {
                              const isInline = !className;
                              return isInline ? (
                                <code className="bg-slate-800 text-primary-400 px-1.5 py-0.5 rounded text-xs font-mono">
                                  {children}
                                </code>
                              ) : (
                                <code className="block bg-slate-800 text-slate-200 p-3 rounded-lg text-xs font-mono overflow-x-auto">
                                  {children}
                                </code>
                              );
                            },
                            pre: ({ children }) => <pre className="mb-2">{children}</pre>,
                            strong: ({ children }) => <strong className="font-semibold text-white">{children}</strong>,
                            em: ({ children }) => <em className="italic">{children}</em>,
                            a: ({ children, href }) => (
                              <a
                                href={href}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="text-primary-400 hover:text-primary-300 underline"
                              >
                                {children}
                              </a>
                            ),
                            h1: ({ children }) => <h1 className="text-lg font-bold text-white mb-2 mt-3 first:mt-0">{children}</h1>,
                            h2: ({ children }) => <h2 className="text-base font-bold text-white mb-2 mt-3 first:mt-0">{children}</h2>,
                            h3: ({ children }) => <h3 className="text-sm font-bold text-white mb-2 mt-2 first:mt-0">{children}</h3>,
                            blockquote: ({ children }) => (
                              <blockquote className="border-l-4 border-primary-500 pl-3 italic text-slate-300 my-2">
                                {children}
                              </blockquote>
                            ),
                          }}
                        >
                          {message.content}
                        </ReactMarkdown>
                      </div>
                    )}
                  </div>
                ))}
              </>
            )}

            {isLoading && (
              <div className="flex items-center gap-2 text-slate-400">
                <Loader2 className="w-4 h-4 text-primary-400 animate-spin" />
                <span className="text-sm">Думаю...</span>
              </div>
            )}

            {error && (
              <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-sm">
                {error}
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* Input */}
          <form onSubmit={handleSubmit} className="p-4 lg:p-6 border-t border-white/5">
            <div className="ai-input-wrapper">
              <div className="ai-input-inner py-2 px-4">
                <input
                  type="text"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  placeholder="Спросите Docwise+"
                  className="flex-1 bg-transparent border-none outline-none text-white placeholder:text-slate-500 text-sm"
                  disabled={isLoading}
                />
                <button
                  type="submit"
                  disabled={!input.trim() || isLoading}
                  className="w-8 h-8 rounded-full bg-primary-500 hover:bg-primary-600 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center text-white transition-colors flex-shrink-0"
                >
                  <ArrowRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          </form>
        </div>
      </SheetContent>
    </Sheet>
  );
}
