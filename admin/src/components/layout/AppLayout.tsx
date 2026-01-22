import { Sidebar } from './Sidebar';
import { Header } from './Header';
import { GradientBackground } from './GradientBackground';
// import { ParticlesCanvas } from './ParticlesCanvas';
import { AnimatedOutlet } from './AnimatedOutlet';

export function AppLayout() {
  return (
    <div className="h-screen bg-dark-900 overflow-hidden">
      {/* Background Layers */}
      <GradientBackground />
      {/* ParticlesCanvas отключён для тестирования производительности */}
      {/* <ParticlesCanvas /> */}

      {/* Layout Container */}
      <div className="relative w-full h-full flex flex-col lg:flex-row p-0 lg:p-6 gap-0 lg:gap-6 z-10">
        {/* Sidebar (скрыт на мобильных и планшетах) */}
        <Sidebar />

        {/* Main Content */}
        <main className="flex-1 glass-panel rounded-none lg:rounded-[2rem] flex flex-col overflow-hidden min-w-0">
          <Header />

          {/* Content Body */}
          <div className="flex-1 min-h-0 overflow-auto">
            <AnimatedOutlet />
          </div>
        </main>
      </div>
    </div>
  );
}
