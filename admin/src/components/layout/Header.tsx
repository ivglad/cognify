import { Search, Bell } from 'lucide-react';
import { useLocation } from 'react-router-dom';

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
  const currentPage = ROUTE_NAMES[location.pathname] || 'Страница';

  return (
    <header className="h-20 flex items-center px-8 border-b border-white/5">
      {/* Breadcrumbs */}
      <nav className="flex text-sm font-medium text-slate-400">
        <span className="hover:text-white cursor-pointer transition">Приложение</span>
        <span className="mx-2">/</span>
        <span className="text-primary-400">{currentPage}</span>
      </nav>

      {/* Spacer */}
      <div className="flex-1" />

      {/* Search + Actions (прижаты справа) */}
      <div className="flex items-center gap-3">
        {/* Search */}
        <div className="relative w-96 hidden md:block">
          <Search
            className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-500"
            aria-hidden="true"
          />
          <input
            type="text"
            placeholder="Поиск по базе знаний..."
            className="glass-input w-full pl-12 pr-4 py-2.5 rounded-full text-sm"
          />
        </div>

        {/* Bell */}
        <button
          type="button"
          className="w-10 h-10 rounded-full glass-input flex items-center justify-center hover:bg-white/10 text-slate-300 transition"
        >
          <span className="sr-only">Уведомления</span>
          <Bell className="w-5 h-5" aria-hidden="true" />
        </button>
      </div>
    </header>
  );
}
