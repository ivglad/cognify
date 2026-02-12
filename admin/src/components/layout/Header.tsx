import { MobileNav } from './MobileNav';

export function Header() {
  return (
    <header className="flex h-16 items-center border-b border-white/5 px-4 lg:h-20 lg:px-8">
      {/* Mobile Menu Button */}
      <MobileNav />

      <div className="flex-1" />
    </header>
  );
}
