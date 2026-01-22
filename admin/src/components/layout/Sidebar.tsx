import { Link, useLocation } from 'react-router-dom';
import { cn } from '@/lib/utils';
import {
  Home,
  FileText,
  MessageSquareText,
  Building,
  Users,
  Send,
  Cpu,
  ShieldCheck,
  KeyRound
} from 'lucide-react';
import { ProfileDropdown } from './ProfileDropdown';

const navigation = [
  { name: 'Дашборд', href: '/', icon: Home },
  { type: 'section', name: 'Контент' },
  { name: 'Документы', href: '/documents', icon: FileText },
  { name: 'История чатов', href: '/chat-history', icon: MessageSquareText },
  { type: 'section', name: 'Управление' },
  { name: 'Организации', href: '/organizations', icon: Building },
  { name: 'Пользователи', href: '/users', icon: Users },
  { type: 'section', name: 'Интеграции' },
  { name: 'Telegram', href: '/integrations/telegram', icon: Send },
  { name: 'LLM Модели', href: '/integrations/llm', icon: Cpu },
  { type: 'section', name: 'Доступы' },
  { name: 'Роли', href: '/access/roles', icon: ShieldCheck },
  { name: 'Разрешения', href: '/access/permissions', icon: KeyRound },
];

export function Sidebar() {
  const location = useLocation();

  return (
    <aside className="hidden lg:flex w-72 glass-panel rounded-[2rem] flex-col overflow-hidden">
      {/* Logo */}
      <div className="h-20 flex items-center justify-center px-20 border-b border-white/5">
        <img src={`${import.meta.env.BASE_URL}/logo.svg`} alt="Docwise Logo" className="w-full h-full object-contain py-5" />
      </div>

      {/* Navigation */}
      <nav className="flex-1 py-6 px-4 space-y-2 overflow-y-auto">
        {navigation.map((item, index) => {
          if (item.type === 'section') {
            return (
              <div key={`section-${index}`} className="pt-4 pb-2 px-2 text-xs font-bold text-slate-500 uppercase tracking-widest">
                {item.name}
              </div>
            );
          }

          const isActive = location.pathname === item.href;
          const Icon = item.icon!;

          return (
            <Link
              key={item.name}
              to={item.href!}
              className={cn(
                isActive
                  ? 'nav-active'
                  : 'text-slate-400 hover:bg-white/10 hover:text-white',
                'flex items-center p-3 rounded-2xl transition-all group border border-transparent'
              )}
            >
              <Icon
                className={cn(
                  isActive ? 'text-primary-400' : 'text-slate-500 group-hover:text-white',
                  'w-5 h-5 mr-3 transition-colors'
                )}
                aria-hidden="true"
              />
              <span className={cn(isActive ? 'font-semibold' : 'font-medium', 'text-sm')}>
                {item.name}
              </span>
            </Link>
          );
        })}
      </nav>

      {/* Profile */}
      <div className="p-4 mt-auto border-t border-white/5">
        <ProfileDropdown />
      </div>
    </aside>
  );
}
