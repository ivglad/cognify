import { Search, Bell, ArrowRight } from 'lucide-react';
import { useState } from 'react';
import { useLocation } from 'react-router-dom';
import { useAppDispatch, useAppSelector } from '@/app/store';
import { openChatWithMessage, selectAIChatOpen } from '@/features/ai-chat';
import { MobileNav } from './MobileNav';
import logoSmall from '/logo-small.png';

const ROUTE_NAMES: Record<string, string> = {
  '/': 'Дашборд',
  '/documents': 'Документы',
  '/chat-history': 'История чатов',
  '/organizations': 'Организации',
  '/users': 'Пользователи',
  '/integrations/telegram': 'Telegram',
  '/integrations/llm': 'LLM Модели',
  '/access/roles': 'Роли',
  '/access/permissions': 'Разрешения',
};

export function Header() {
  const location = useLocation();
  const dispatch = useAppDispatch();
  const isChatOpen = useAppSelector(selectAIChatOpen);
  const [searchQuery, setSearchQuery] = useState('');
  const currentPage = ROUTE_NAMES[location.pathname] || 'Страница';

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    // Открываем чат с сообщением (если есть) или без
    dispatch(openChatWithMessage(searchQuery.trim() || undefined));
    setSearchQuery('');
  };

  return (
    <header className="h-16 lg:h-20 flex items-center px-4 lg:px-8 border-b border-white/5">
      {/* Mobile Menu Button */}
      <MobileNav />

      {/* Breadcrumbs */}
      <nav className="flex text-sm font-medium text-slate-400 ml-3 lg:ml-0 overflow-hidden">
        <span className="hover:text-white cursor-pointer transition hidden md:inline">Приложение</span>
        <span className="mx-2 hidden md:inline">/</span>
        <span className="text-primary-400 truncate">{currentPage}</span>
      </nav>

      {/* Spacer */}
      <div className="flex-1" />

      {/* Search + Actions (прижаты справа) */}
      <div className="flex items-center gap-2 lg:gap-3">
        {/* AI Search - скрыт когда открыт чат, только на sm+ */}
        {!isChatOpen && (
          <form onSubmit={handleSearchSubmit} className="ai-input-wrapper w-32 sm:w-48 md:w-56 lg:w-64 xl:w-80 2xl:w-96 hover:w-36 sm:hover:w-52 md:hover:w-64 lg:hover:w-72 xl:hover:w-[360px] 2xl:hover:w-[420px] hidden sm:block">
            <div className="ai-input-inner py-1.5 lg:py-2 px-3 lg:px-4">
              <Search
                className="w-4 lg:w-5 h-4 lg:h-5 text-slate-500 flex-shrink-0"
                aria-hidden="true"
              />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Спросите Docwise+"
                className="flex-1 bg-transparent border-none outline-none text-white placeholder:text-slate-500 text-sm ml-2 lg:ml-3"
              />
              <button
                type="submit"
                className="w-7 h-7 lg:w-8 lg:h-8 rounded-full bg-primary-500 hover:bg-primary-600 flex items-center justify-center text-white transition-colors flex-shrink-0"
              >
                <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </form>
        )}

        {/* Mobile AI Logo - только на xs, открывает чат */}
        {!isChatOpen && (
          <button
            type="button"
            onClick={() => dispatch(openChatWithMessage(undefined))}
            className="w-9 h-9 rounded-full glass-input flex items-center justify-center hover:bg-white/10 transition sm:hidden"
            title="Открыть Docwise+ AI"
          >
            <img src={logoSmall} alt="Docwise+ AI" className="w-5 h-5 object-contain" />
          </button>
        )}

        {/* Bell */}
        <button
          type="button"
          className="w-9 h-9 lg:w-10 lg:h-10 rounded-full glass-input flex items-center justify-center hover:bg-white/10 text-slate-300 transition"
        >
          <span className="sr-only">Уведомления</span>
          <Bell className="w-4 h-4 lg:w-5 lg:h-5" aria-hidden="true" />
        </button>
      </div>
    </header>
  );
}
