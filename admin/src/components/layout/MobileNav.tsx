import { useState, useEffect, useRef, type TouchEvent as ReactTouchEvent } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { cn } from '@/lib/utils';
import { useAppDispatch } from '@/app/store';
import { openChatWithMessage } from '@/features/ai-chat';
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
  KeyRound,
  LogOut,
  Search,
  ArrowRight,
  Bell
} from 'lucide-react';
import { useCurrentUser, useLogout } from '@/features/auth';
import logoSmall from '/logo-empty.png';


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
    <>
      {/* Overlay когда открыто */}
      {isOpen && (
        <div
          className="fixed inset-0 bg-black/60 z-40 lg:hidden animate-in fade-in duration-200"
          onClick={handleOverlayClick}
        />
      )}

      {/* Drawer */}
      <div
        className={cn(
          "fixed inset-x-0 bottom-0 z-50 lg:hidden",
          "transition-transform duration-300 ease-out",
          isDragging && "transition-none"
        )}
        style={{
          transform: isOpen
            ? `translateY(${isDragging ? Math.max(-dragOffset, 0) : 0}px)`
            : `translateY(calc(100% - ${PEEK_HEIGHT + (isDragging ? Math.min(dragOffset, 300) : 0)}px))`,
          height: '85vh',
        }}
      >
        <div className="h-full bg-slate-900 rounded-t-[20px] flex flex-col shadow-2xl border-t border-white/10">
          {/* Handle area - для свайпа */}
          <div
            className="relative flex items-center justify-between px-4 py-4 cursor-grab active:cursor-grabbing touch-none select-none"
            onTouchStart={handleTouchStart}
            onTouchMove={handleTouchMove}
            onTouchEnd={handleTouchEnd}
            onClick={!isOpen ? handlePeekClick : undefined}
          >
            {isOpen ? (
              // Когда открыто - просто полоска по центру
              <>
                <div className="w-10" /> {/* Spacer */}
                <div className="h-1.5 w-12 rounded-full bg-white/20" />
                <div className="w-10" /> {/* Spacer */}
              </>
            ) : (
              // Когда закрыто (peek) - логотип слева, инпут по центру, уведомления справа
              <>
                {/* Линия-handle сверху по центру */}
                <div className="absolute top-2 left-1/2 -translate-x-1/2 h-1 w-10 rounded-full bg-white/20" />

                <div className="flex items-center w-full px-2 mt-2 gap-3">
                  {/* Логотип слева */}
                  <img
                    src={logoSmall}
                    alt="Docwise+"
                    className="w-10 h-10 object-contain flex-shrink-0"
                  />

                  {/* Инпут "Спросите Docwise" */}
                  <div
                    onClick={handleOpenAIChat}
                    className="flex-1 cursor-pointer ai-input-wrapper"
                  >
                    <div className="ai-input-inner py-1 px-1 flex items-center justify-between h-10">
                      <div className="flex items-center min-w-0 ml-2">
                        <span className="text-sm text-slate-500">Спросите</span>
                        <img
                          src={`${import.meta.env.BASE_URL}/logo.svg`}
                          alt="Docwise"
                          className="h-3 mx-1.5 opacity-60"
                        />
                        <span className="text-sm text-slate-500"></span>
                      </div>
                      <div className="w-7 h-7 rounded-full bg-primary-500 flex items-center justify-center text-white flex-shrink-0 ml-1">
                        <ArrowRight className="w-4 h-4" />
                      </div>
                    </div>
                  </div>

                  {/* Кнопка уведомлений */}
                  <button
                    className="w-10 h-10 rounded-full glass-input flex items-center justify-center hover:bg-white/10 transition border border-white/10 flex-shrink-0"
                    title="Уведомления"
                  >
                    <Bell className="w-5 h-5 text-slate-300" />
                  </button>
                </div>
              </>
            )}
          </div>


          {/* Контент drawer - видим только когда открыт */}
          <div className={cn(
            "flex flex-col flex-1 overflow-hidden transition-opacity duration-200",
            isOpen ? "opacity-100" : "opacity-0 pointer-events-none"
          )}>
            {/* Logo - уменьшенный */}
            <div className="flex items-center justify-center pb-4 border-b border-white/5">
              <img
                src={`${import.meta.env.BASE_URL}/logo.svg`}
                alt="Docwise Logo"
                className="h-6"
              />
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
        </div>
      </div>
    </>
  );
}
