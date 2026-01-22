import { LayoutList, LayoutGrid } from 'lucide-react';
import { cn } from '@/lib/utils';
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import type { ViewMode } from '@/hooks/useViewMode';

interface ViewModeToggleProps {
  viewMode: ViewMode;
  onChange: (mode: ViewMode) => void;
  className?: string;
}

/**
 * Переключатель режима отображения (таблица/сетка).
 * Скрыт на мобильных устройствах.
 */
export function ViewModeToggle({ viewMode, onChange, className }: ViewModeToggleProps) {
  return (
    <div className={cn('hidden md:flex items-center gap-1 glass-input rounded-full p-1', className)}>
      <Tooltip>
        <TooltipTrigger asChild>
          <button
            type="button"
            onClick={() => onChange('table')}
            className={cn(
              'p-2 rounded-full transition-colors',
              viewMode === 'table'
                ? 'bg-primary-500 text-white'
                : 'text-slate-400 hover:text-white hover:bg-white/10'
            )}
          >
            <LayoutList className="w-4 h-4" />
          </button>
        </TooltipTrigger>
        <TooltipContent>Таблица</TooltipContent>
      </Tooltip>
      <Tooltip>
        <TooltipTrigger asChild>
          <button
            type="button"
            onClick={() => onChange('grid')}
            className={cn(
              'p-2 rounded-full transition-colors',
              viewMode === 'grid'
                ? 'bg-primary-500 text-white'
                : 'text-slate-400 hover:text-white hover:bg-white/10'
            )}
          >
            <LayoutGrid className="w-4 h-4" />
          </button>
        </TooltipTrigger>
        <TooltipContent>Сетка</TooltipContent>
      </Tooltip>
    </div>
  );
}
