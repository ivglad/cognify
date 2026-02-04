import { type ReactNode, useState, useEffect } from 'react';
import { ArrowUp, ArrowDown, ArrowUpDown, ChevronRight } from 'lucide-react';
import { cn } from '@/lib/utils';
import { useResponsiveLayout } from '@/hooks';
import type { ViewMode } from '@/hooks/useViewMode';

export interface Column<T> {
  key: string;
  header: string | ReactNode;
  sortable?: boolean;
  className?: string;
  headerClassName?: string;
  render?: (item: T, index: number) => ReactNode;
  /** Скрыть колонку на мобильных */
  hideOnMobile?: boolean;
  /** Показать как основной заголовок карточки на мобильных */
  mobileTitle?: boolean;
  /** Показать как подзаголовок карточки на мобильных */
  mobileSubtitle?: boolean;
}

interface DataTableProps<T> {
  data: T[];
  columns: Column<T>[];
  sort?: string;
  onSortChange?: (sort: string) => void;
  onRowClick?: (item: T) => void;
  isLoading?: boolean;
  emptyMessage?: string;
  className?: string;
  rowClassName?: string | ((item: T, index: number) => string);
  getRowKey?: (item: T, index: number) => string | number;
  /** Режим отображения (только для десктопа, на мобильных всегда grid) */
  viewMode?: ViewMode;
}

export function DataTable<T extends { id?: string | number }>({
  data,
  columns,
  sort,
  onSortChange,
  onRowClick,
  isLoading = false,
  emptyMessage = 'Нет данных',
  className,
  rowClassName,
  getRowKey,
  viewMode = 'table',
}: DataTableProps<T>) {
  // Определение текущей сортировки
  const currentSortField = sort?.replace(/^-/, '') ?? '';
  const isDescending = sort?.startsWith('-') ?? false;

  const handleSort = (columnKey: string) => {
    if (!onSortChange) return;

    if (currentSortField === columnKey) {
      // Переключение направления
      onSortChange(isDescending ? columnKey : `-${columnKey}`);
    } else {
      // Новое поле, по умолчанию DESC
      onSortChange(`-${columnKey}`);
    }
  };

  const renderSortIcon = (columnKey: string) => {
    if (currentSortField !== columnKey) {
      return <ArrowUpDown className="h-4 w-4 text-slate-600" />;
    }
    return isDescending ? (
      <ArrowDown className="text-primary-400 h-4 w-4" />
    ) : (
      <ArrowUp className="text-primary-400 h-4 w-4" />
    );
  };

  const getKey = (item: T, index: number): string | number => {
    if (getRowKey) return getRowKey(item, index);
    if ('id' in item) return item.id as string | number;
    return index;
  };

  const getRowClassName = (item: T, index: number): string => {
    if (typeof rowClassName === 'function') {
      return rowClassName(item, index);
    }
    return rowClassName ?? '';
  };

  const { isMobile, isTablet } = useResponsiveLayout();

  // Определяем эффективный режим отображения
  // На мобильных и планшетах всегда grid, на десктопе — по выбору
  const effectiveViewMode = isTablet ? 'grid' : viewMode;

  // Получаем колонки для мобильного отображения
  const titleColumn = columns.find((col) => col.mobileTitle);
  const subtitleColumn = columns.find((col) => col.mobileSubtitle);
  const mobileColumns = columns.filter(
    (col) => !col.hideOnMobile && !col.mobileTitle && !col.mobileSubtitle
  );

  // Рендер значения ячейки
  const renderCellValue = (item: T, column: Column<T>, index: number): ReactNode => {
    if (column.render) {
      return column.render(item, index);
    }
    return ((item as Record<string, unknown>)[column.key] as ReactNode) ?? '-';
  };

  // Delay loading skeleton to avoid flashing
  const [showSkeleton, setShowSkeleton] = useState(false);

  useEffect(() => {
    let timeout: NodeJS.Timeout;
    if (isLoading) {
      timeout = setTimeout(() => setShowSkeleton(true), 200);
    } else {
      setShowSkeleton(false);
    }
    return () => clearTimeout(timeout);
  }, [isLoading]);

  // Grid-вид (мобильные/планшеты или десктоп с viewMode='grid')
  if (effectiveViewMode === 'grid') {
    // На десктопе — компактные карточки в flex-wrap
    const isDesktopGrid = !isTablet && viewMode === 'grid';

    return (
      <div
        key="grid-view"
        className={cn(
          isDesktopGrid ? 'flex flex-wrap gap-4' : 'space-y-3',
          'animate-fade-in-no-border',
          className
        )}
      >
        {isLoading ? (
          // Скелетон загрузки (только после задержки)
          showSkeleton ? (
            Array.from({ length: 6 }).map((_, index) => (
              <div
                key={`skeleton-${index}`}
                className={cn(
                  'glass-input space-y-3 rounded-xl border-white/10 p-4',
                  isDesktopGrid && 'w-[calc(50%-0.5rem)] min-w-[320px]' // 2 колонки на больших экранах
                )}
              >
                <div className="h-5 w-2/3 animate-pulse rounded bg-white/5" />
                <div className="h-4 w-1/2 animate-pulse rounded bg-white/5" />
                <div className="flex gap-2">
                  <div className="h-6 w-16 animate-pulse rounded bg-white/5" />
                  <div className="h-6 w-20 animate-pulse rounded bg-white/5" />
                </div>
              </div>
            ))
          ) : null
        ) : data.length === 0 ? (
          <div className="glass-input w-full rounded-xl border-white/10 p-8 text-center text-slate-500">
            {emptyMessage}
          </div>
        ) : (
          data.map((item, index) => (
            <div
              key={getKey(item, index)}
              className={cn(
                'glass-input cursor-pointer rounded-xl border-white/10 p-4 transition',
                isMobile ? 'active:bg-white/10' : 'hover:bg-white/5',
                isDesktopGrid && 'w-[calc(50%-0.5rem)] min-w-[320px] flex-shrink-0', // 2 колонки
                getRowClassName(item, index)
              )}
              onClick={onRowClick ? () => onRowClick(item) : undefined}
            >
              {/* Заголовок и стрелка */}
              <div className="mb-3 flex items-center justify-between gap-3">
                <div className="min-w-0 flex-1">
                  {titleColumn && (
                    <div className="truncate font-semibold text-white">
                      {renderCellValue(item, titleColumn, index)}
                    </div>
                  )}
                </div>
                <ChevronRight className="h-5 w-5 flex-shrink-0 text-slate-500" />
              </div>

              {/* Подзаголовок и остальные поля в строку */}
              <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
                {subtitleColumn && (
                  <div className="text-sm text-slate-400">
                    {renderCellValue(item, subtitleColumn, index)}
                  </div>
                )}
                {mobileColumns.map((column) => (
                  <div key={column.key} className="flex items-center text-sm">
                    {renderCellValue(item, column, index)}
                  </div>
                ))}
              </div>
            </div>
          ))
        )}
      </div>
    );
  }

  // Десктопный вид — таблица
  return (
    <div
      key="table-view"
      className={cn(
        'glass-input animate-fade-in-no-border overflow-hidden rounded-[1.5rem] border-white/10',
        className
      )}
    >
      <div className="max-h-[60vh] overflow-x-hidden overflow-y-auto">
        <table className="w-full border-collapse">
          <thead>
            <tr className="sticky top-0 z-10 border-b border-white/5">
              {columns.map((column) => (
                <th
                  key={column.key}
                  className={cn(
                    'bg-[#161b22] p-6 text-left text-xs font-bold tracking-wider text-slate-400 uppercase',
                    column.sortable &&
                      'cursor-pointer transition-colors select-none hover:text-white',
                    column.className,
                    column.headerClassName
                  )}
                  onClick={column.sortable ? () => handleSort(column.key) : undefined}
                >
                  <div className="flex items-center gap-2">
                    {column.header}
                    {column.sortable && renderSortIcon(column.key)}
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {isLoading ? (
              // Скелетон загрузки (только после задержки)
              showSkeleton ? (
                Array.from({ length: 5 }).map((_, index) => (
                  <tr key={`skeleton-${index}`} className="border-b border-white/5">
                    {columns.map((column) => (
                      <td key={column.key} className={cn('p-6', column.className)}>
                        <div className="h-4 animate-pulse rounded bg-white/5" />
                      </td>
                    ))}
                  </tr>
                ))
              ) : null
            ) : data.length === 0 ? (
              // Пустое состояние
              <tr>
                <td colSpan={columns.length} className="p-12 text-center text-slate-500">
                  {emptyMessage}
                </td>
              </tr>
            ) : (
              // Данные
              data.map((item, index) => (
                <tr
                  key={getKey(item, index)}
                  className={cn(
                    'group cursor-pointer border-b border-white/5 transition hover:bg-white/5',
                    getRowClassName(item, index)
                  )}
                  onClick={onRowClick ? () => onRowClick(item) : undefined}
                >
                  {columns.map((column) => (
                    <td key={column.key} className={cn('p-6', column.className)}>
                      {renderCellValue(item, column, index)}
                    </td>
                  ))}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
