import { type ReactNode, useState, useEffect } from 'react';
import { ArrowUp, ArrowDown, ArrowUpDown } from 'lucide-react';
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
  /** Скрыть колонку в компактном grid-виде */
  hideOnMobile?: boolean;
  /** Показать как основной заголовок карточки */
  mobileTitle?: boolean;
  /** Показать как подзаголовок карточки */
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
  /** Режим отображения: table = таблица, grid = плитки */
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
  // Сортировка
  const currentSortField = sort?.replace(/^-/, '') ?? '';
  const isDescending = sort?.startsWith('-') ?? false;

  const handleSort = (columnKey: string) => {
    if (!onSortChange) return;
    if (currentSortField === columnKey) {
      onSortChange(isDescending ? columnKey : `-${columnKey}`);
    } else {
      onSortChange(`-${columnKey}`);
    }
  };

  const renderSortIcon = (columnKey: string) => {
    if (currentSortField !== columnKey) {
      return <ArrowUpDown className="h-4 w-4 text-slate-600" />;
    }
    return isDescending ? (
      <ArrowDown className="h-4 w-4 text-primary-400" />
    ) : (
      <ArrowUp className="h-4 w-4 text-primary-400" />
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

  const { isMobile } = useResponsiveLayout();

  const isGrid = viewMode === 'grid';

  // Колонки для grid-карточек
  const titleColumn = columns.find((col) => col.mobileTitle);
  const subtitleColumn = columns.find((col) => col.mobileSubtitle);
  const actionsColumn = columns.find((col) => col.key === 'actions');
  const compactColumns = columns.filter(
    (col) => !col.hideOnMobile && !col.mobileTitle && !col.mobileSubtitle && col.key !== 'actions' && col.key !== 'checkbox'
  );

  // Рендер значения ячейки
  const renderCellValue = (item: T, column: Column<T>, index: number): ReactNode => {
    if (column.render) {
      return column.render(item, index);
    }
    return ((item as Record<string, unknown>)[column.key] as ReactNode) ?? '-';
  };

  // Задержка скелетона
  const [showSkeleton, setShowSkeleton] = useState(false);

  useEffect(() => {
    let timeout: ReturnType<typeof setTimeout>;
    if (isLoading) {
      timeout = setTimeout(() => setShowSkeleton(true), 200);
    } else {
      setShowSkeleton(false);
    }
    return () => clearTimeout(timeout);
  }, [isLoading]);

  // Скелетон — grid
  if (isLoading && showSkeleton && isGrid) {
    return (
      <div className={cn('flex flex-wrap gap-4', className)}>
        {Array.from({ length: 6 }).map((_, index) => (
          <div
            key={`skeleton-${index}`}
            className={cn(
              'glass-input space-y-3 rounded-xl border-white/10 p-4',
              !isMobile && 'w-[calc(50%-0.5rem)] min-w-[320px]'
            )}
          >
            <div className="h-5 w-2/3 animate-pulse rounded bg-white/5" />
            <div className="h-4 w-1/2 animate-pulse rounded bg-white/5" />
          </div>
        ))}
      </div>
    );
  }

  // Скелетон — таблица
  if (isLoading && showSkeleton && !isGrid) {
    return (
      <div className={cn('glass-input overflow-hidden rounded-3xl border-white/10', className)}>
        <table className="w-full border-collapse">
          <thead>
            <tr className="border-b border-white/5">
              {columns.map((col) => (
                <th key={col.key} className="bg-[#161b22] p-5 text-left text-xs font-bold tracking-wider text-slate-400 uppercase">
                  {col.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {Array.from({ length: 5 }).map((_, index) => (
              <tr key={`skeleton-${index}`} className="border-b border-white/5">
                {columns.map((col) => (
                  <td key={col.key} className={cn('p-5', col.className)}>
                    <div className="h-4 animate-pulse rounded bg-white/5" />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }

  // Пустое состояние
  if (!isLoading && data.length === 0) {
    return (
      <div className={cn('glass-input w-full rounded-xl border-white/10 p-8 text-center text-slate-500', className)}>
        {emptyMessage}
      </div>
    );
  }

  if (isLoading) return null;

  // Grid-вид (плитки)
  if (isGrid) {
    return (
      <div className={cn('flex flex-wrap gap-4 animate-fade-in-no-border', className)}>
        {data.map((item, index) => (
          <div
            key={getKey(item, index)}
            className={cn(
              'glass-input cursor-pointer rounded-xl border-white/10 p-4 transition hover:bg-white/5 group w-full sm:w-[calc(50%-0.5rem)] min-w-[240px]',
              getRowClassName(item, index)
            )}
            onClick={onRowClick ? () => onRowClick(item) : undefined}
          >
            {/* Заголовок и действия */}
            <div className="mb-3 flex items-center justify-between gap-3">
              <div className="min-w-0 flex-1">
                {titleColumn && (
                  <div className="break-words font-semibold text-white">
                    {renderCellValue(item, titleColumn, index)}
                  </div>
                )}
              </div>
              {actionsColumn && (
                <div className="shrink-0" onClick={(e) => e.stopPropagation()}>
                  {renderCellValue(item, actionsColumn, index)}
                </div>
              )}
            </div>
            {/* Подзаголовок и поля */}
            <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
              {subtitleColumn && (
                <div className="text-sm text-slate-400">
                  {renderCellValue(item, subtitleColumn, index)}
                </div>
              )}
              {compactColumns.map((column) => (
                <div key={column.key} className="flex items-center text-sm">
                  {renderCellValue(item, column, index)}
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    );
  }

  // Table-вид (HTML-таблица)
  return (
    <div className={cn('glass-input animate-fade-in-no-border overflow-hidden rounded-3xl border-white/10', className)}>
      <div className="max-h-[60vh] overflow-x-auto overflow-y-auto">
        <table className="w-full border-collapse">
          <thead>
            <tr className="sticky top-0 z-10 border-b border-white/5">
              {columns.map((column) => (
                <th
                  key={column.key}
                  className={cn(
                    'bg-[#161b22] p-5 text-left text-xs font-bold tracking-wider text-slate-400 uppercase',
                    column.sortable && 'cursor-pointer transition-colors select-none hover:text-white',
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
            {data.map((item, index) => (
              <tr
                key={getKey(item, index)}
                className={cn(
                  'group cursor-pointer border-b border-white/5 transition hover:bg-white/5',
                  getRowClassName(item, index)
                )}
                onClick={onRowClick ? () => onRowClick(item) : undefined}
              >
                {columns.map((column) => (
                  <td key={column.key} className={cn('p-5', column.className)}>
                    {renderCellValue(item, column, index)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
