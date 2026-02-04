import { Outlet } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import { Header } from './Header';
import { MobileNav } from './MobileNav';
import { GradientBackground } from './GradientBackground';
import { AIChatPanel } from '@/features/ai-chat';

export function AppLayout() {
  return (
    <div className="bg-dark-900 h-screen overflow-hidden">
      {/* Background Layers */}
      <GradientBackground />

      {/* Layout Container */}
      <div className="relative z-10 flex h-full w-full gap-0 p-0 lg:gap-6 lg:p-6">
        {/* Sidebar (скрыт на мобильных и планшетах) */}
        <Sidebar />

        {/* Main Content */}
        <main className="glass-panel flex min-w-0 flex-1 flex-col overflow-hidden rounded-none lg:rounded-[2rem]">
          {/* Header - скрыт на мобильных */}
          <div className="hidden lg:block">
            <Header />
          </div>

          {/* Content Body - pb-20 на мобильных для компенсации peek bar */}
          <div className="min-h-0 flex-1 overflow-auto pb-20 lg:pb-0">
            <Outlet />
          </div>
        </main>
      </div>

      {/* Mobile Navigation - показывается только на мобильных */}
      <MobileNav />

      {/* AI Chat Panel - Sheet renders its own portal */}
      <AIChatPanel />
    </div>
  );
}
