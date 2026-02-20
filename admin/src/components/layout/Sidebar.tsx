import { Link, useLocation } from 'react-router-dom';
import { useSelector } from 'react-redux';
import { selectIsSuperAdmin, selectTenantName } from '@/features/auth/authSlice';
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
  FlaskConical,
} from 'lucide-react';
import { ProfileDropdown } from './ProfileDropdown';

const navigation = [
  { name: 'Дашборд', href: '/', icon: Home },
  { type: 'separator' },
  { name: 'Документы', href: '/documents', icon: FileText },
  { name: 'История чатов', href: '/chat-history', icon: MessageSquareText },
  { type: 'separator' },
  { name: 'Организации', href: '/organizations', icon: Building },
  { name: 'Пользователи', href: '/users', icon: Users },
  { type: 'separator' },
  { name: 'Telegram', href: '/integrations/telegram', icon: Send },
  { name: 'LLM Модели', href: '/integrations/llm', icon: Cpu },
  { name: 'Demo-доступ', href: '/integrations/demo', icon: FlaskConical },
  { type: 'separator' },
  { name: 'Роли', href: '/access/roles', icon: ShieldCheck },
];

export function Sidebar() {
  const location = useLocation();
  const isSuperAdmin = useSelector(selectIsSuperAdmin);
  const tenantName = useSelector(selectTenantName);

  return (
    <aside className="glass-panel hidden w-72 flex-col overflow-hidden rounded-[2rem] lg:flex">
      {/* Logo */}
      <div className="flex flex-col items-center border-b border-white/5 px-20 py-5">
        <img
          src={`${import.meta.env.BASE_URL}/logo.svg`}
          alt="Docwise Logo"
          className="h-10 w-full object-contain"
        />
        {tenantName && (
          <span className="mt-2 text-xs font-medium text-slate-400 tracking-wide uppercase">
            {tenantName}
          </span>
        )}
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
            // Hide Demo settings
            if (item.href === '/integrations/demo') return null;
          }

          if (item.type === 'separator') {
            return (
              <div
                key={`separator-${index}`}
                className="my-2 border-t border-white/5"
              />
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
