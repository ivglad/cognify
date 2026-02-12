import { useState, useEffect, useRef } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useSelector } from 'react-redux';
import { selectIsSuperAdmin } from '@/features/auth/authSlice';
import { cn } from '@/lib/utils';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';
import {
  LogOut,
  Home,
  FileText,
  MessageSquareText,
  Users,
  MoreHorizontal,
  Send,
  Cpu,
  ShieldCheck,
  Building,
} from 'lucide-react';
import { useCurrentUser, useLogout } from '@/features/auth';

// Основные пункты нижней панели (до 4 + «Ещё»)
const bottomTabs = [
  { name: 'Главная', href: '/', icon: Home },
  { name: 'Документы', href: '/documents', icon: FileText },
  { name: 'Чаты', href: '/chat-history', icon: MessageSquareText },
  { name: 'Люди', href: '/users', icon: Users },
];

// Дополнительные пункты в панели «Ещё»
const moreNavigation = [
  { name: 'Организации', href: '/organizations', icon: Building, superAdminOnly: true },
  { name: 'Telegram', href: '/integrations/telegram', icon: Send },
  { name: 'LLM Модели', href: '/integrations/llm', icon: Cpu, superAdminOnly: true },
  { name: 'Роли', href: '/access/roles', icon: ShieldCheck },
];

export function MobileNav() {
  const [isMoreOpen, setIsMoreOpen] = useState(false);
  const panelRef = useRef<HTMLDivElement>(null);
  const location = useLocation();
  const isSuperAdmin = useSelector(selectIsSuperAdmin);
  const { data: user } = useCurrentUser();
  const logout = useLogout();

  // Закрываем панель при смене роута
  useEffect(() => {
    setIsMoreOpen(false);
  }, [location.pathname]);

  const handleLogout = () => {
    logout.mutate();
    setIsMoreOpen(false);
  };

  // Проверяем, активен ли какой-то пункт из «Ещё»
  const isMoreActive = moreNavigation.some((item) => location.pathname === item.href);

  return (
    <>
      {/* Закреплённая нижняя панель */}
      <div className="glass-panel fixed inset-x-0 bottom-0 z-50 rounded-none border-x-0 border-b-0 lg:hidden">
        <nav className="flex items-stretch justify-around">
          {bottomTabs.map((tab) => {
            const isActive = location.pathname === tab.href;
            const Icon = tab.icon;

            return (
              <Link
                key={tab.href}
                to={tab.href}
                className={cn(
                  'flex flex-1 flex-col items-center gap-1 py-2 pt-3 transition-colors',
                  isActive ? 'text-primary-400' : 'text-slate-500 active:text-slate-300'
                )}
              >
                <Icon className="h-5 w-5" />
                <span className="text-[10px] font-medium">{tab.name}</span>
              </Link>
            );
          })}

          {/* Кнопка «Ещё» */}
          <button
            onClick={() => setIsMoreOpen((prev) => !prev)}
            className={cn(
              'flex flex-1 flex-col items-center gap-1 py-2 pt-3 transition-colors',
              isMoreActive || isMoreOpen ? 'text-primary-400' : 'text-slate-500 active:text-slate-300'
            )}
          >
            <MoreHorizontal className="h-5 w-5" />
            <span className="text-[10px] font-medium">Ещё</span>
          </button>
        </nav>

        {/* Safe area для устройств с вырезом */}
        <div className="h-[env(safe-area-inset-bottom)]" />
      </div>

      {/* Overlay с лёгким затемнением (30%) */}
      <div
        className={cn(
          'fixed inset-0 z-40 bg-black/30 transition-opacity duration-200 lg:hidden',
          isMoreOpen ? 'opacity-100' : 'pointer-events-none opacity-0'
        )}
        onClick={() => setIsMoreOpen(false)}
      />

      {/* Выдвижная панель «Ещё» */}
      <div
        ref={panelRef}
        className={cn(
          'glass-panel fixed inset-x-0 bottom-0 z-50 rounded-t-[20px] border-white/10 transition-transform duration-300 ease-out lg:hidden',
          isMoreOpen ? 'translate-y-0' : 'translate-y-full'
        )}
      >
        {/* Ручка */}
        <div className="mx-auto mt-3 h-1.5 w-12 rounded-full bg-white/20" />

        <div className="flex flex-col px-4 pb-6 pt-2">
          <nav className="space-y-1">
            {moreNavigation
              .filter((item) => !item.superAdminOnly || isSuperAdmin)
              .map((item) => {
                const isActive = location.pathname === item.href;
                const Icon = item.icon;

                return (
                  <Link
                    key={item.href}
                    to={item.href}
                    onClick={() => setIsMoreOpen(false)}
                    className={cn(
                      isActive ? 'nav-active' : 'text-slate-400 hover:bg-white/10 hover:text-white',
                      'group flex items-center rounded-xl p-3 transition-all'
                    )}
                  >
                    <Icon
                      className={cn(
                        isActive ? 'text-primary-400' : 'text-slate-500 group-hover:text-white',
                        'mr-3 h-5 w-5 transition-colors'
                      )}
                      aria-hidden="true"
                    />
                    <span className={cn(isActive ? 'font-bold' : 'font-medium', 'text-sm')}>
                      {item.name}
                    </span>
                  </Link>
                );
              })}
          </nav>

          {/* Профиль и выход */}
          <div className="mt-4 border-t border-white/5 pt-4">
            <div className="flex items-center gap-3 rounded-xl bg-white/5 px-3 py-2">
              <div className="from-primary-500 flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-gradient-to-br to-purple-600 text-sm font-bold text-white ring-2 ring-white/10">
                {user?.name?.charAt(0) || 'A'}
              </div>
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-semibold text-white">{user?.name || 'Admin'}</p>
                <p className="truncate text-xs text-slate-400">
                  {user?.email || 'admin@docwise.ru'}
                </p>
              </div>
              <Tooltip>
                <TooltipTrigger asChild>
                  <button
                    onClick={handleLogout}
                    className="rounded-lg p-2 text-red-400 transition hover:bg-red-500/10"
                  >
                    <LogOut className="h-5 w-5" />
                  </button>
                </TooltipTrigger>
                <TooltipContent>Выйти</TooltipContent>
              </Tooltip>
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
