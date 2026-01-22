import { FileText, Trash2, Download, MoreVertical, Loader2 } from 'lucide-react';
import { DataTable, type Column, StatusBadge } from '@/components/shared';
import { Checkbox } from '@/components/ui/checkbox';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { useMediaQuery, type ViewMode } from '@/hooks';
import type { Document, RagStatus } from '../types';

interface DocumentsTableProps {
  data: Document[];
  isLoading?: boolean;
  sort?: string;
  onSortChange?: (sort: string) => void;
  onEdit?: (doc: Document) => void;
  onDelete?: (doc: Document) => void;
  selectedIds?: number[];
  onSelectionChange?: (ids: number[]) => void;
  viewMode?: ViewMode;
}

// Маппинг статусов RAG на отображение
const ragStatusConfig: Record<RagStatus, { label: string; variant: 'success' | 'error' | 'warning' | 'info' | 'default' }> = {
  queued: { label: 'В очереди', variant: 'default' },
  converted: { label: 'Ожидание', variant: 'default' },
  chunked: { label: 'Ожидание', variant: 'default' },
  embedded: { label: 'Ожидание', variant: 'default' },
  indexed: { label: 'Индексирован', variant: 'success' },
  retrying: { label: 'Повтор', variant: 'warning' },
  error: { label: 'Ошибка', variant: 'error' },
};

export function DocumentsTable({
  data,
  isLoading,
  sort,
  onSortChange,
  onEdit,
  onDelete,
  selectedIds = [],
  onSelectionChange,
  viewMode,
}: DocumentsTableProps) {
  const isMobile = useMediaQuery('(max-width: 768px)');
  const allSelected = data.length > 0 && selectedIds.length === data.length;
  const someSelected = selectedIds.length > 0 && selectedIds.length < data.length;

  const handleSelectAll = (checked: boolean) => {
    if (checked) {
      onSelectionChange?.(data.map((doc) => doc.id));
    } else {
      onSelectionChange?.([]);
    }
  };

  const handleSelectOne = (id: number, checked: boolean) => {
    if (checked) {
      onSelectionChange?.([...selectedIds, id]);
    } else {
      onSelectionChange?.(selectedIds.filter((selectedId) => selectedId !== id));
    }
  };

  const columns: Column<Document>[] = [
    {
      key: 'checkbox',
      header: (
        <Checkbox
          checked={allSelected}
          ref={(el) => {
            if (el) {
              (el as HTMLButtonElement).dataset.state = someSelected ? 'indeterminate' : allSelected ? 'checked' : 'unchecked';
            }
          }}
          onCheckedChange={(checked) => handleSelectAll(!!checked)}
          onClick={(e) => e.stopPropagation()}
          className="border-white/20 data-[state=checked]:bg-primary-500 data-[state=checked]:border-primary-500"
        />
      ),
      className: 'w-12',
      headerClassName: 'w-12',
      hideOnMobile: true,
      render: (doc) => (
        <Checkbox
          checked={selectedIds.includes(doc.id)}
          onCheckedChange={(checked) => handleSelectOne(doc.id, !!checked)}
          onClick={(e) => e.stopPropagation()}
          className="border-white/20 data-[state=checked]:bg-primary-500 data-[state=checked]:border-primary-500"
        />
      ),
    },
    {
      key: 'name',
      header: 'Название',
      sortable: true,
      mobileTitle: true,
      render: (doc) => (
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-primary-500/20 flex items-center justify-center flex-shrink-0">
            <FileText className="w-5 h-5 text-primary-400" />
          </div>
          <div className="min-w-0">
            <span className="font-medium text-white block truncate">{doc.name}</span>
            <span className="text-xs text-slate-500">{doc.user.name}</span>
          </div>
        </div>
      ),
    },
    {
      key: 'user.name',
      header: 'Владелец',
      mobileSubtitle: true,
      hideOnMobile: true,
      render: (doc) => <span className="text-slate-300">{doc.user.name}</span>,
    },
    {
      key: 'rag_status',
      header: 'Статус',
      render: (doc) => {
        const config = ragStatusConfig[doc.rag_status];
        return (
          <StatusBadge
            label={config.label}
            variant={config.variant}
          />
        );
      },
    },
    {
      key: 'roles',
      header: 'Доступ',
      hideOnMobile: true,
      render: (doc) => (
        <div className="flex flex-wrap gap-1">
          {doc.roles.length === 0 ? (
            <span className="text-slate-500 text-sm">Все</span>
          ) : (
            doc.roles.map((role) => (
              <StatusBadge
                key={role.id}
                label={role.name}
                variant="info"
              />
            ))
          )}
        </div>
      ),
    },
    {
      key: 'created_at',
      header: 'Создан',
      sortable: true,
      hideOnMobile: true,
      render: (doc) => (
        <span className="text-slate-400 text-sm">
          {new Date(doc.created_at).toLocaleDateString('ru-RU')}
        </span>
      ),
    },
    {
      key: 'actions',
      header: '',
      className: 'w-24',
      hideOnMobile: true,
      render: (doc) => (
        <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
          <Tooltip>
            <TooltipTrigger asChild>
              <a
                href={doc.file_url}
                target="_blank"
                rel="noopener noreferrer"
                onClick={(e) => e.stopPropagation()}
                className="p-2 rounded-lg hover:bg-white/10 text-slate-400 hover:text-white transition-colors"
              >
                <Download className="w-4 h-4" />
              </a>
            </TooltipTrigger>
            <TooltipContent>Скачать</TooltipContent>
          </Tooltip>
          <Tooltip>
            <TooltipTrigger asChild>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  onDelete?.(doc);
                }}
                className="p-2 rounded-lg hover:bg-red-500/20 text-slate-400 hover:text-red-400 transition-colors"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </TooltipTrigger>
            <TooltipContent>Удалить</TooltipContent>
          </Tooltip>
        </div>
      ),
    },
  ];

  // Кастомный grid-рендер с кнопкой удаления (для grid-режима и мобильных)
  if (viewMode === 'grid' || isMobile) {
    return (
      <div className={isMobile ? 'space-y-3' : 'flex flex-wrap gap-4'}>
        {isLoading ? (
          Array.from({ length: 6 }).map((_, index) => (
            <div
              key={`skeleton-${index}`}
              className={`glass-input rounded-xl p-4 space-y-3 ${!isMobile ? 'w-[calc(33.333%-1rem)] min-w-[280px]' : ''}`}
            >
              <div className="h-5 w-2/3 bg-white/5 rounded animate-pulse" />
              <div className="h-4 w-1/2 bg-white/5 rounded animate-pulse" />
            </div>
          ))
        ) : data.length === 0 ? (
          <div className="glass-input rounded-xl p-8 text-center text-slate-500 w-full">
            Документы не найдены
          </div>
        ) : (
          data.map((doc) => {
            const statusConfig = ragStatusConfig[doc.rag_status];
            return (
              <div
                key={doc.id}
                className={`glass-input rounded-xl p-4 hover:bg-white/5 transition cursor-pointer group relative ${!isMobile ? 'w-[calc(33.333%-1rem)] min-w-[280px]' : ''}`}
                onClick={() => onEdit?.(doc)}
              >
                {/* Заголовок */}
                <div className="flex items-center gap-3 mb-3">
                  <div className="w-10 h-10 rounded-lg bg-primary-500/20 flex items-center justify-center flex-shrink-0">
                    <FileText className="w-5 h-5 text-primary-400" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="text-white font-semibold truncate">{doc.name}</div>
                    <div className="text-slate-400 text-sm">{doc.user.name}</div>
                  </div>
                  {/* Кнопка действий */}
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <button
                        onClick={(e) => e.stopPropagation()}
                        className={`p-2 rounded-lg hover:bg-white/10 text-slate-400 hover:text-white transition-colors ${isMobile ? 'opacity-100' : 'opacity-0 group-hover:opacity-100'}`}
                      >
                        <MoreVertical className="w-4 h-4" />
                      </button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end" className="glass-panel border-white/10 bg-dark-800">
                      <DropdownMenuItem
                        onClick={(e) => {
                          e.stopPropagation();
                          if (doc.file_url) window.open(doc.file_url, '_blank');
                        }}
                        className="text-slate-300 hover:text-white hover:bg-white/10 cursor-pointer"
                      >
                        <Download className="w-4 h-4 mr-2" />
                        Скачать
                      </DropdownMenuItem>
                      <DropdownMenuItem
                        onClick={(e) => {
                          e.stopPropagation();
                          onDelete?.(doc);
                        }}
                        className="text-red-400 hover:text-red-300 hover:bg-red-500/10 cursor-pointer"
                      >
                        <Trash2 className="w-4 h-4 mr-2" />
                        Удалить
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                </div>
                {/* Статус и дата */}
                <div className="flex items-center gap-3">
                  {['queued', 'converted', 'chunked', 'embedded', 'retrying'].includes(doc.rag_status) ? (
                    <div className="flex items-center gap-1.5 px-2 py-1 rounded-full bg-blue-500/20 text-blue-400 text-xs font-medium">
                      <Loader2 className="w-3 h-3 animate-spin" />
                      {statusConfig.label}
                    </div>
                  ) : (
                    <StatusBadge label={statusConfig.label} variant={statusConfig.variant} />
                  )}
                  <span className="text-slate-500 text-sm">
                    {new Date(doc.created_at).toLocaleDateString('ru-RU')}
                  </span>
                </div>
              </div>
            );
          })
        )}
      </div>
    );
  }

  return (
    <DataTable
      data={data}
      columns={columns}
      sort={sort}
      onSortChange={onSortChange}
      isLoading={isLoading}
      emptyMessage="Документы не найдены"
      onRowClick={onEdit}
      viewMode={viewMode}
    />
  );
}
