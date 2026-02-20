import * as React from 'react';
import { DayPicker } from 'react-day-picker';
import { ru } from 'date-fns/locale';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { cn } from '@/lib/utils';

export type CalendarProps = React.ComponentProps<typeof DayPicker>;

function Calendar({ className, classNames, showOutsideDays = true, ...props }: CalendarProps) {
  return (
    <DayPicker
      locale={ru}
      showOutsideDays={showOutsideDays}
      className={cn('p-3', className)}
      classNames={{
        root: 'rdp-root',
        months: 'flex flex-col sm:flex-row gap-4',
        month: 'flex flex-col gap-2',
        month_caption: 'flex justify-center pt-1 relative items-center',
        caption_label: 'text-sm font-medium text-white capitalize',
        nav: 'flex items-center gap-1',
        button_previous: cn(
          'absolute left-1 h-7 w-7 flex items-center justify-center rounded-lg',
          'bg-transparent text-slate-400 hover:text-white hover:bg-white/10 transition-colors'
        ),
        button_next: cn(
          'absolute right-1 h-7 w-7 flex items-center justify-center rounded-lg',
          'bg-transparent text-slate-400 hover:text-white hover:bg-white/10 transition-colors'
        ),
        month_grid: 'w-full border-collapse',
        weekdays: 'flex',
        weekday: 'text-slate-500 rounded-md w-9 font-normal text-[0.8rem] text-center',
        week: 'flex w-full mt-2',
        day: 'relative p-0 text-center text-sm focus-within:relative focus-within:z-20',
        day_button: cn(
          'h-9 w-9 rounded-lg text-sm font-normal text-slate-300',
          'hover:bg-white/10 hover:text-white transition-colors',
          'focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-0'
        ),
        selected: '[&>button]:bg-primary-500 [&>button]:text-white [&>button]:hover:bg-primary-600',
        today: '[&>button]:bg-white/10 [&>button]:text-white',
        outside: '[&>button]:text-slate-600 [&>button]:opacity-50',
        disabled: '[&>button]:text-slate-600 [&>button]:opacity-30 [&>button]:cursor-not-allowed',
        hidden: 'invisible',
        ...classNames,
      }}
      components={{
        Chevron: ({ orientation }) =>
          orientation === 'left' ? (
            <ChevronLeft className="h-4 w-4" />
          ) : (
            <ChevronRight className="h-4 w-4" />
          ),
      }}
      {...props}
    />
  );
}

Calendar.displayName = 'Calendar';
export { Calendar };
