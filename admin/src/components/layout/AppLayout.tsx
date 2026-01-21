import { Sidebar } from './Sidebar';
import { Header } from './Header';
import { GradientBackground } from './GradientBackground';
import { ParticlesCanvas } from './ParticlesCanvas';
import { AnimatedOutlet } from './AnimatedOutlet';

export function AppLayout() {
  return (
    <div className="h-screen bg-dark-900 overflow-hidden">
      {/* Background Layers */}
      <GradientBackground />
      <ParticlesCanvas />

      {/* Layout Container */}
      <div className="relative w-full h-full flex p-6 gap-6 z-10">
        {/* Sidebar */}
        <Sidebar />

        {/* Main Content */}
        <main className="flex-1 glass-panel rounded-[2rem] flex flex-col overflow-hidden">
          <Header />

          {/* Scrollable Body */}
          <div className="flex-1 overflow-auto p-8">
            <AnimatedOutlet />
          </div>
        </main>
      </div>
    </div>
  );
}
