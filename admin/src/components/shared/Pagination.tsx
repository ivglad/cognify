import { ChevronLeft, ChevronRight } from 'lucide-react';
import { cn } from '@/lib/utils';

interface PaginationProps {
  currentPage: number;
  lastPage: number;
  onPageChange: (page: number) => void;
  className?: string;
}

export function Pagination({ currentPage, lastPage, onPageChange, className }: PaginationProps) {
  if (lastPage <= 1) return null;

  // Генерация номеров страниц для отображения
  const getPageNumbers = (): (number | 'ellipsis')[] => {
    const pages: (number | 'ellipsis')[] = [];
    const delta = 2; // Количество страниц вокруг текущей

    // Всегда показываем первую страницу
    pages.push(1);

    // Добавляем ellipsis если нужно
    if (currentPage - delta > 2) {
      pages.push('ellipsis');
    }

    // Страницы вокруг текущей
    for (let i = Math.max(2, currentPage - delta); i <= Math.min(lastPage - 1, currentPage + delta); i++) {
      pages.push(i);
    }

    // Добавляем ellipsis перед последней если нужно
    if (currentPage + delta < lastPage - 1) {
      pages.push('ellipsis');
    }

    // Всегда показываем последнюю страницу (если она не первая)
    if (lastPage > 1) {
      pages.push(lastPage);
    }

    return pages;
  };

  const pageNumbers = getPageNumbers();

  return (
    <div className={cn('flex items-center justify-center gap-1', className)}>
      {/* Кнопка "Назад" */}
      <button
        onClick={() => onPageChange(currentPage - 1)}
        disabled={currentPage === 1}
        className={cn(
          'w-9 h-9 rounded-xl flex items-center justify-center transition-all',
          currentPage === 1
            ? 'text-slate-600 cursor-not-allowed'
            : 'text-slate-400 hover:bg-white/10 hover:text-white'
        )}
      >
        <ChevronLeft className="w-5 h-5" />
      </button>

      {/* Номера страниц */}
      {pageNumbers.map((page, index) => {
        if (page === 'ellipsis') {
          return (
            <span key={`ellipsis-${index}`} className="w-9 h-9 flex items-center justify-center text-slate-500">
              ...
            </span>
          );
        }

        const isActive = page === currentPage;
        return (
          <button
            key={page}
            onClick={() => onPageChange(page)}
            className={cn(
              'w-9 h-9 rounded-xl text-sm font-medium transition-all',
              isActive
                ? 'bg-primary-500/20 text-primary-400 border border-primary-500/30'
                : 'text-slate-400 hover:bg-white/10 hover:text-white'
            )}
          >
            {page}
          </button>
        );
      })}

      {/* Кнопка "Вперёд" */}
      <button
        onClick={() => onPageChange(currentPage + 1)}
        disabled={currentPage === lastPage}
        className={cn(
          'w-9 h-9 rounded-xl flex items-center justify-center transition-all',
          currentPage === lastPage
            ? 'text-slate-600 cursor-not-allowed'
            : 'text-slate-400 hover:bg-white/10 hover:text-white'
        )}
      >
        <ChevronRight className="w-5 h-5" />
      </button>
    </div>
  );
}
