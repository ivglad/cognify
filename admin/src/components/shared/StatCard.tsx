import { type ReactNode } from 'react';
import { cn } from '@/lib/utils';

interface StatCardProps {
  label: string;
  value: string | number;
  icon: ReactNode;
  variant?: 'primary' | 'amber' | 'green' | 'red';
  className?: string;
}

const variantStyles = {
  primary: 'bg-primary-500/20 text-primary-400',
  amber: 'bg-amber-500/20 text-amber-400',
  green: 'bg-green-500/20 text-green-400',
  red: 'bg-red-500/20 text-red-400',
};

export function StatCard({ label, value, icon, variant = 'primary', className }: StatCardProps) {
  return (
    <div className={cn('glass-input p-2.5 sm:p-4 rounded-xl sm:rounded-2xl flex items-center justify-between gap-3 transition-all duration-200 hover:bg-white/5', className)}>
      <div className="flex flex-col justify-center min-w-0">
        <div className="text-slate-400 text-[10px] sm:text-xs font-bold uppercase tracking-wider truncate">{label}</div>
        <div className="text-lg sm:text-xl font-bold text-white leading-tight mt-0.5">
          {typeof value === 'number' ? value.toLocaleString('ru-RU') : value}
        </div>
      </div>
      <div className={cn('w-7 h-7 sm:w-10 sm:h-10 rounded-full flex items-center justify-center flex-shrink-0 transition-transform duration-200 group-hover:scale-110', variantStyles[variant])}>
        {icon}
      </div>
    </div>
  );
}
