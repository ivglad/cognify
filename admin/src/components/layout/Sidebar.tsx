import { Link, useLocation } from 'react-router-dom';
import { useSelector } from 'react-redux';
import { selectIsSuperAdmin } from '@/features/auth/authSlice';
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
  KeyRound,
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
  const isSuperAdmin = useSelector(selectIsSuperAdmin);

  return (
    <aside className="glass-panel hidden w-72 flex-col overflow-hidden rounded-[2rem] lg:flex">
      {/* Logo */}
      <div className="flex h-20 items-center justify-center border-b border-white/5 px-20">
        <img
          src={`${import.meta.env.BASE_URL}/logo.svg`}
          alt="Docwise Logo"
          className="h-full w-full object-contain py-5"
        />
      </div>

      {/* Navigation */}
      <nav className="flex-1 space-y-2 overflow-y-auto px-4 py-6">
        {navigation.map((item, index) => {
          // Filter items for non-super admins
          if (!isSuperAdmin) {
            // Hide Organizations
            if (item.href === '/organizations') return null;
            // Hide LLM Models
            if (item.href === '/integrations/llm') return null;
          }

          if (item.type === 'section') {
            return (
              <div
                key={`section-${index}`}
                className="px-2 pt-4 pb-2 text-xs font-bold tracking-widest text-slate-500 uppercase"
              >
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
                isActive ? 'nav-active' : 'text-slate-400 hover:bg-white/10 hover:text-white',
                'group flex items-center rounded-2xl border border-transparent p-3 transition-all outline-none focus:outline-none focus-visible:ring-0 focus-visible:outline-none'
              )}
            >
              <Icon
                className={cn(
                  isActive ? 'text-primary-400' : 'text-slate-500 group-hover:text-white',
                  'mr-3 h-6 w-6 transition-colors'
                )}
                aria-hidden="true"
              />
              <span className={cn(isActive ? 'font-bold' : 'font-medium')}>{item.name}</span>
            </Link>
          );
        })}
      </nav>

      {/* Profile */}
      <div className="mt-auto border-t border-white/5 p-4">
        <ProfileDropdown />
      </div>
    </aside>
  );
}
