import { Sidebar } from './Sidebar';
import { Header } from './Header';
import { GradientBackground } from './GradientBackground';
import { AnimatedOutlet } from './AnimatedOutlet';
import { AIChatPanel } from '@/features/ai-chat';
import { useAppSelector } from '@/app/store';
import { selectAIChatOpen } from '@/features/ai-chat';
import { cn } from '@/lib/utils';

export function AppLayout() {
  const isChatOpen = useAppSelector(selectAIChatOpen);

  return (
    <div className="h-screen bg-dark-900 overflow-hidden">
      {/* Background Layers */}
      <GradientBackground />

      {/* Layout Container */}
      <div className="relative w-full h-full flex p-0 lg:p-6 gap-0 lg:gap-6 z-10">
        {/* Sidebar (скрыт на мобильных и планшетах) */}
        <Sidebar />

        {/* Main Content */}
        <main className="glass-panel rounded-none lg:rounded-[2rem] flex flex-col overflow-hidden min-w-0 flex-1 transition-[flex-grow] duration-200 ease-out">
          <Header />

          {/* Content Body */}
          <div className="flex-1 min-h-0 overflow-auto">
            <AnimatedOutlet />
          </div>
        </main>

        {/* AI Chat Panel - абсолютно позиционирована на мобильных, в flex на десктопе */}
        <aside className={cn(
          'fixed lg:static top-0 right-0 bottom-0 w-full sm:w-96 z-50 lg:z-auto will-change-transform',
          'transition-transform duration-200 ease-out',
          isChatOpen 
            ? 'translate-x-0 lg:w-[420px] lg:flex-shrink-0' 
            : 'translate-x-full lg:w-0 lg:overflow-hidden'
        )}>
          <div className="h-full lg:py-0">
            <AIChatPanel />
          </div>
        </aside>
      </div>
    </div>
  );
}
