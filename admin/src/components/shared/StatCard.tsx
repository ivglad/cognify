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
    <div className={cn('glass-input p-3 rounded-2xl flex items-center justify-between', className)}>
      <div>
        <div className="text-slate-400 text-[10px] sm:text-xs font-bold uppercase">{label}</div>
        <div className="text-lg sm:text-xl font-bold text-white mt-0.5">
          {typeof value === 'number' ? value.toLocaleString('ru-RU') : value}
        </div>
      </div>
      <div className={cn('w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0', variantStyles[variant])}>
        {icon}
      </div>
    </div>
  );
}
