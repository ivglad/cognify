import { useState, useEffect, useRef, type TouchEvent as ReactTouchEvent } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { cn } from '@/lib/utils';
import { Drawer, DrawerContent, DrawerTrigger, DrawerTitle } from '@/components/ui/drawer';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';
import { useAppDispatch } from '@/app/store';
import { openChatWithMessage } from '@/features/ai-chat';
import {
  Menu,
  LogOut,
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
import { useCurrentUser, useLogout } from '@/features/auth';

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

const PEEK_HEIGHT = 80; // Высота peek-области в пикселях

export function MobileNav() {
  const [isOpen, setIsOpen] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const [dragOffset, setDragOffset] = useState(0);
  const startYRef = useRef(0);
  const location = useLocation();
  const dispatch = useAppDispatch();
  const { data: user } = useCurrentUser();
  const logout = useLogout();

  // Закрываем drawer при смене роута
  useEffect(() => {
    setIsOpen(false);
  }, [location.pathname]);

  const handleNavClick = () => {
    setIsOpen(false);
  };

  const handleLogout = () => {
    logout.mutate();
    setIsOpen(false);
  };

  const handleTouchStart = (e: ReactTouchEvent) => {
    startYRef.current = e.touches[0].clientY;
    setIsDragging(true);
  };

  const handleTouchMove = (e: ReactTouchEvent) => {
    if (!isDragging) return;
    const currentY = e.touches[0].clientY;
    const diff = startYRef.current - currentY;
    setDragOffset(diff);
  };

  const handleTouchEnd = () => {
    setIsDragging(false);
    // Если свайпнули вверх больше чем на 50px — открываем
    if (dragOffset > 50) {
      setIsOpen(true);
    } else if (dragOffset < -50) {
      setIsOpen(false);
    }
    setDragOffset(0);
  };

  const handlePeekClick = () => {
    setIsOpen(true);
  };

  const handleOverlayClick = () => {
    setIsOpen(false);
  };

  const handleOpenAIChat = (e: React.MouseEvent) => {
    e.stopPropagation();
    dispatch(openChatWithMessage(undefined));
  };

  return (
    <Drawer open={isOpen} onOpenChange={setIsOpen}>
      <DrawerTrigger asChild>
        <button
          className="glass-input flex h-10 w-10 items-center justify-center rounded-full text-slate-300 transition hover:bg-white/10 lg:hidden"
          aria-label="Открыть меню"
        >
          <Menu className="h-5 w-5" />
        </button>
      </DrawerTrigger>
      <DrawerContent className="h-[85vh] bg-slate-900" aria-describedby={undefined}>
        <DrawerTitle className="sr-only">Меню навигации</DrawerTitle>
        <div className="flex h-full flex-col pt-4">
          {/* Logo */}
          <div className="flex items-center justify-center border-b border-white/5 pb-4">
            <img src={`${import.meta.env.BASE_URL}/logo.svg`} alt="Docwise Logo" className="h-8" />
          </div>

          {/* Navigation */}
          <nav className="flex-1 space-y-1 overflow-y-auto px-4 py-4">
            {navigation.map((item, index) => {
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
                  onClick={handleNavClick}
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

          {/* Profile */}
          <div className="border-t border-white/5 p-4">
            <div className="flex items-center gap-3 rounded-xl bg-white/5 px-3 py-2">
              <div className="from-primary-500 flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-full bg-gradient-to-br to-purple-600 text-sm font-bold text-white ring-2 ring-white/10">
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
      </DrawerContent>
    </Drawer>
  );
}
