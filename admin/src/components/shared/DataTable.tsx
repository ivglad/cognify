import { type ReactNode } from 'react';
import { ArrowUp, ArrowDown, ArrowUpDown, ChevronRight } from 'lucide-react';
import { cn } from '@/lib/utils';
import { useMediaQuery } from '@/hooks';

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
      return <ArrowUpDown className="w-4 h-4 text-slate-600" />;
    }
    return isDescending ? (
      <ArrowDown className="w-4 h-4 text-primary-400" />
    ) : (
      <ArrowUp className="w-4 h-4 text-primary-400" />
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

  const isMobile = useMediaQuery('(max-width: 768px)');

  // Получаем колонки для мобильного отображения
  const titleColumn = columns.find((col) => col.mobileTitle);
  const subtitleColumn = columns.find((col) => col.mobileSubtitle);
  const mobileColumns = columns.filter((col) => !col.hideOnMobile && !col.mobileTitle && !col.mobileSubtitle);

  // Рендер значения ячейки
  const renderCellValue = (item: T, column: Column<T>, index: number): ReactNode => {
    if (column.render) {
      return column.render(item, index);
    }
    return ((item as Record<string, unknown>)[column.key] as ReactNode) ?? '-';
  };

  // Мобильный вид — карточки
  if (isMobile) {
    return (
      <div className={cn('space-y-3', className)}>
        {isLoading ? (
          // Скелетон загрузки
          Array.from({ length: 5 }).map((_, index) => (
            <div key={`skeleton-${index}`} className="glass-input rounded-xl p-4 space-y-3">
              <div className="h-5 w-2/3 bg-white/5 rounded animate-pulse" />
              <div className="h-4 w-1/2 bg-white/5 rounded animate-pulse" />
              <div className="flex gap-2">
                <div className="h-6 w-16 bg-white/5 rounded animate-pulse" />
                <div className="h-6 w-20 bg-white/5 rounded animate-pulse" />
              </div>
            </div>
          ))
        ) : data.length === 0 ? (
          <div className="glass-input rounded-xl p-8 text-center text-slate-500">
            {emptyMessage}
          </div>
        ) : (
          data.map((item, index) => (
            <div
              key={getKey(item, index)}
              className={cn(
                'glass-input rounded-xl p-4 active:bg-white/10 transition cursor-pointer',
                getRowClassName(item, index)
              )}
              onClick={onRowClick ? () => onRowClick(item) : undefined}
            >
              {/* Заголовок и подзаголовок */}
              <div className="flex items-start justify-between gap-3 mb-3">
                <div className="flex-1 min-w-0">
                  {titleColumn && (
                    <div className="text-white font-semibold truncate">
                      {renderCellValue(item, titleColumn, index)}
                    </div>
                  )}
                  {subtitleColumn && (
                    <div className="text-slate-400 text-sm truncate mt-0.5">
                      {renderCellValue(item, subtitleColumn, index)}
                    </div>
                  )}
                </div>
                <ChevronRight className="w-5 h-5 text-slate-500 flex-shrink-0" />
              </div>

              {/* Остальные поля */}
              <div className="flex flex-wrap gap-2">
                {mobileColumns.map((column) => (
                  <div key={column.key} className="text-sm">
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
    <div className={cn('glass-input rounded-[1.5rem] overflow-hidden flex flex-col max-h-[60vh]', className)}>
      {/* Фиксированный заголовок */}
      <div className="flex-shrink-0 bg-black/20 border-b border-white/5">
        <table className="w-full">
          <thead>
            <tr>
              {columns.map((column) => (
                <th
                  key={column.key}
                  className={cn(
                    'text-slate-400 text-xs uppercase font-bold tracking-wider p-6 text-left',
                    column.sortable && 'cursor-pointer select-none hover:text-white transition-colors',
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
        </table>
      </div>

      {/* Скроллируемое тело таблицы */}
      <div className="flex-1 overflow-y-auto overflow-x-hidden">
        <table className="w-full">
          <tbody>
            {isLoading ? (
              // Скелетон загрузки
              Array.from({ length: 5 }).map((_, index) => (
                <tr key={`skeleton-${index}`} className="border-b border-white/5">
                  {columns.map((column) => (
                    <td key={column.key} className="p-6">
                      <div className="h-4 bg-white/5 rounded animate-pulse" />
                    </td>
                  ))}
                </tr>
              ))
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
                    'border-b border-white/5 hover:bg-white/5 transition cursor-pointer group',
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
