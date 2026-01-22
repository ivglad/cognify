import { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Menu } from 'lucide-react';
import { cn } from '@/lib/utils';
import {
  Drawer,
  DrawerContent,
  DrawerTrigger,
  DrawerTitle,
} from '@/components/ui/drawer';
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from '@/components/ui/tooltip';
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
import { useCurrentUser, useLogout } from '@/features/auth';
import { LogOut } from 'lucide-react';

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

export function MobileNav() {
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const { data: user } = useCurrentUser();
  const logout = useLogout();

  const handleNavClick = () => {
    setOpen(false);
  };

  const handleLogout = () => {
    logout.mutate();
    setOpen(false);
  };

  return (
    <Drawer open={open} onOpenChange={setOpen}>
      <DrawerTrigger asChild>
        <button
          className="lg:hidden w-10 h-10 rounded-full glass-input flex items-center justify-center hover:bg-white/10 text-slate-300 transition"
          aria-label="Открыть меню"
        >
          <Menu className="w-5 h-5" />
        </button>
      </DrawerTrigger>
      <DrawerContent className="h-[85vh] bg-slate-900" aria-describedby={undefined}>
        <DrawerTitle className="sr-only">Меню навигации</DrawerTitle>
        <div className="flex flex-col h-full pt-4">
          {/* Logo */}
          <div className="flex items-center justify-center pb-4 border-b border-white/5">
            <img src={`${import.meta.env.BASE_URL}/logo.svg`} alt="Docwise Logo" className="h-8" />
          </div>

          {/* Navigation */}
          <nav className="flex-1 py-4 px-4 space-y-1 overflow-y-auto">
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
                  onClick={handleNavClick}
                  className={cn(
                    isActive
                      ? 'nav-active'
                      : 'text-slate-400 hover:bg-white/10 hover:text-white',
                    'flex items-center p-3 rounded-xl transition-all group border border-transparent'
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
          <div className="p-4 border-t border-white/5">
            <div className="flex items-center gap-3 px-3 py-2 rounded-xl bg-white/5">
              <div className="h-10 w-10 flex-shrink-0 rounded-full bg-gradient-to-br from-primary-500 to-purple-600 flex items-center justify-center text-white font-bold text-sm ring-2 ring-white/10">
                {user?.name?.charAt(0) || 'A'}
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-semibold text-white truncate">{user?.name || 'Admin'}</p>
                <p className="text-xs text-slate-400 truncate">{user?.email || 'admin@docwise.ru'}</p>
              </div>
              <Tooltip>
                <TooltipTrigger asChild>
                  <button
                    onClick={handleLogout}
                    className="p-2 rounded-lg text-red-400 hover:bg-red-500/10 transition"
                  >
                    <LogOut className="w-5 h-5" />
                  </button>
                </TooltipTrigger>
                <TooltipContent>Выйти</TooltipContent>
              </Tooltip>
            </div>
          </div>
        </div>
      </DrawerContent>
    </Drawer>
  );
}
