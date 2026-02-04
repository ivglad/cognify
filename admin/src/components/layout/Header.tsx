import { useState } from 'react';
import { Bell } from 'lucide-react';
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
    <header className="flex h-16 items-center border-b border-white/5 px-4 lg:h-20 lg:px-8">
      {/* Mobile Menu Button */}
      <MobileNav />

      {/* Breadcrumbs */}
      <nav className="ml-3 flex text-sm font-medium text-slate-400 lg:ml-0">
        <span className="hidden cursor-pointer transition hover:text-white sm:inline">
          Приложение
        </span>
        <span className="mx-2 hidden sm:inline">/</span>
        <span className="text-primary-400">{currentPage}</span>
      </nav>

      {/* Spacer */}
      <div className="flex-1" />

      {/* Search + Actions (прижаты справа) */}
      <div className="flex items-center gap-2 lg:gap-3">
        {/* Bell */}
        <button
          type="button"
          className="glass-input flex h-9 w-9 items-center justify-center rounded-full text-slate-300 transition hover:bg-white/10 lg:h-10 lg:w-10"
        >
          <span className="sr-only">Уведомления</span>
          <Bell className="h-4 w-4 lg:h-5 lg:w-5" aria-hidden="true" />
        </button>
      </div>
    </header>
  );
}
