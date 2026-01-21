import { type ReactNode } from 'react';
import { ArrowUp, ArrowDown, ArrowUpDown } from 'lucide-react';
import { cn } from '@/lib/utils';

export interface Column<T> {
  key: string;
  header: string | ReactNode;
  sortable?: boolean;
  className?: string;
  headerClassName?: string;
  render?: (item: T, index: number) => ReactNode;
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
                      {column.render
                        ? column.render(item, index)
                        : ((item as Record<string, unknown>)[column.key] as ReactNode) ?? '-'}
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
