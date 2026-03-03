import { useEffect, useState } from 'react';
import { Upload, Trash2 } from 'lucide-react';
import { useSelector } from 'react-redux';
import { Button } from '@/components/ui/button';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { SearchInput, Pagination, ViewModeToggle } from '@/components/shared';
import { useTableState, useViewMode } from '@/hooks';
import { selectIsSuperAdmin, selectUser } from '@/features/auth/authSlice';
import { useOrganizations } from '@/features/organizations/api';
import {
  useDocuments,
  useAvailableRoles,
  useUploadDocumentsBatch,
  useUpdateDocument,
  useDeleteDocument,
} from './api';
import {
  DocumentsTable,
  UploadDocumentSheet,
  DocumentFormSheet,
  DeleteDocumentDialog,
} from './components';
import type { BatchUploadRejectedItem, Document, UploadDocumentsBatchDto, UpdateDocumentDto } from './types';

const REJECTED_FILES_STORAGE_KEY = 'documents:last-rejected-files';

function toRussianReason(reason: string): string {
  const normalized = reason.trim().toLowerCase();

  if (!normalized) {
    return 'Неизвестная ошибка при загрузке';
  }

  if (normalized.includes('уже загружен в этой организации')) {
    return 'Документ с таким содержимым уже загружен в этой организации';
  }

  if (normalized.includes('уже существует')) {
    return 'Документ с таким содержимым уже существует';
  }

  if (normalized.includes('duplicate key') || normalized.includes('unique violation') || normalized.includes('sqlstate')) {
    return 'Документ с таким содержимым уже загружен';
  }

  if (normalized.includes('invalid file') || normalized.includes('invalid format')) {
    return 'Некорректный формат файла';
  }

  if (normalized.includes('too large') || normalized.includes('max')) {
    return 'Файл превышает допустимый размер';
  }

  if (
    /[а-яё]/i.test(reason)
    && !normalized.includes('sqlstate')
    && !normalized.includes('duplicate key')
    && !normalized.includes('insert into')
  ) {
    return reason;
  }

  return 'Не удалось загрузить файл';
}

function readRejectedFromStorage(): BatchUploadRejectedItem[] {
  if (typeof window === 'undefined') {
    return [];
  }

  const raw = window.localStorage.getItem(REJECTED_FILES_STORAGE_KEY);
  if (!raw) {
    return [];
  }

  try {
    const parsed = JSON.parse(raw) as BatchUploadRejectedItem[];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function DocumentsPage() {
  const isSuperAdmin = useSelector(selectIsSuperAdmin);
  const currentUser = useSelector(selectUser);
  const tableState = useTableState({ defaultSort: '-created_at' });
  const { viewMode, setViewMode } = useViewMode();

  // Получаем список организаций
  const { data: organizationsData } = useOrganizations({ per_page: 100 });
  const organizations = organizationsData?.data ?? [];

  // Фильтр по организации (только для Super Admin)
  const [tenantFilter, setTenantFilter] = useState<string>('');

  // Состояние модальных окон
  const [uploadOpen, setUploadOpen] = useState(false);
  const [editOpen, setEditOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [selectedDocument, setSelectedDocument] = useState<Document | null>(null);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [lastRejected, setLastRejected] = useState<BatchUploadRejectedItem[]>(readRejectedFromStorage);

  // API
  const queryParams = {
    ...tableState.queryParams,
    tenant_id: tenantFilter ? parseInt(tenantFilter, 10) : undefined,
  };
  const rolesTenantId = tenantFilter ? parseInt(tenantFilter, 10) : undefined;
  const { data, isLoading } = useDocuments(queryParams);
  const { data: roles = [] } = useAvailableRoles(rolesTenantId);
  const uploadMutation = useUploadDocumentsBatch();
  const updateMutation = useUpdateDocument();
  const deleteMutation = useDeleteDocument();

  const clearRejectedMessage = () => {
    setLastRejected([]);
  };

  useEffect(() => {
    if (typeof window === 'undefined') {
      return;
    }

    if (lastRejected.length === 0) {
      window.localStorage.removeItem(REJECTED_FILES_STORAGE_KEY);
      return;
    }

    window.localStorage.setItem(REJECTED_FILES_STORAGE_KEY, JSON.stringify(lastRejected));
  }, [lastRejected]);

  // Обработчики
  const handleUpload = () => {
    clearRejectedMessage();
    setUploadOpen(true);
  };

  const handleEdit = (doc: Document) => {
    setSelectedDocument(doc);
    setEditOpen(true);
  };

  const handleDelete = (doc: Document) => {
    setSelectedDocument(doc);
    setDeleteOpen(true);
  };

  const handleUploadSubmit = async (formData: UploadDocumentsBatchDto) => {
    clearRejectedMessage();
    const result = await uploadMutation.mutateAsync(formData);
    setLastRejected(result.rejected ?? []);
    setUploadOpen(false);
  };

  const handleEditSubmit = async (formData: UpdateDocumentDto) => {
    if (selectedDocument) {
      await updateMutation.mutateAsync({ id: selectedDocument.id, ...formData });
      setEditOpen(false);
    }
  };

  const handleConfirmDelete = async () => {
    if (selectedDocument) {
      await deleteMutation.mutateAsync(selectedDocument.id);
      clearRejectedMessage();
      setDeleteOpen(false);
    }
  };

  const handleBulkDelete = async () => {
    for (const id of selectedIds) {
      await deleteMutation.mutateAsync(id);
    }
    clearRejectedMessage();
    setSelectedIds([]);
  };

  return (
    <div className="p-4 lg:p-8 space-y-4 lg:space-y-6">
      {/* Заголовок */}
      <div className="flex flex-col gap-3 lg:gap-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="min-w-0">
            <h1 className="text-2xl lg:text-4xl font-bold text-white tracking-tight">Документы</h1>
            <p className="text-slate-400 text-sm lg:text-base mt-1">База знаний системы</p>
          </div>
          <div className="flex gap-3 flex-shrink-0">
            {selectedIds.length > 0 && (
              <Button
                onClick={handleBulkDelete}
                variant="outline"
                className="border-red-500/30 text-red-400 hover:bg-red-500/20 flex-1 sm:flex-initial"
              >
                <Trash2 className="w-4 h-4 mr-2" />
                <span className="hidden xs:inline">Удалить </span>({selectedIds.length})
              </Button>
            )}
            <Button onClick={handleUpload} className="bg-primary-500 hover:bg-primary-600 text-white flex-1 sm:flex-initial">
              <Upload className="w-4 h-4 mr-2" />
              Загрузить
            </Button>
          </div>
        </div>

        {/* Фильтры */}
        <div className="flex flex-col sm:flex-row gap-3 lg:gap-4 flex-wrap">
          <div className="flex gap-3 items-center w-full sm:max-w-md">
            <SearchInput
              value={tableState.search}
              onChange={tableState.setSearch}
              placeholder="Поиск по названию..."
              className="flex-1"
            />
            <ViewModeToggle viewMode={viewMode} onChange={setViewMode} />
          </div>
          <div className="flex gap-3 flex-1 sm:flex-initial">

            {/* Фильтр по организации (только для Super Admin) */}
            {isSuperAdmin && (
              <Select value={tenantFilter} onValueChange={(v) => setTenantFilter(v === 'all' ? '' : v)}>
                <SelectTrigger className="w-full sm:w-[200px] glass-input border-white/10 text-white">
                  <SelectValue placeholder="Все организации" />
                </SelectTrigger>
                <SelectContent className="glass-panel border-white/10">
                  <SelectItem value="all">Все организации</SelectItem>
                  {organizations.map((org) => (
                    <SelectItem key={org.id} value={org.id.toString()}>
                      {org.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            )}
          </div>
        </div>
      </div>

      {lastRejected.length > 0 && (
        <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-4 space-y-2">
          <p className="text-sm font-medium text-amber-200">Отклонённые файлы при последней загрузке:</p>
          <ul className="space-y-1">
            {lastRejected.map((item, index) => (
              <li key={`${item.file_name}-${index}`} className="text-sm text-amber-100">
                <span className="font-medium">{item.file_name}</span>: {toRussianReason(item.reason)}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Таблица */}
      <DocumentsTable
        data={data?.data ?? []}
        isLoading={isLoading}
        sort={tableState.sort}
        onSortChange={tableState.setSort}
        onEdit={handleEdit}
        onDelete={handleDelete}
        selectedIds={selectedIds}
        onSelectionChange={setSelectedIds}
        viewMode={viewMode}
      />

      {/* Пагинация */}
      {data?.meta && (
        <Pagination
          currentPage={data.meta.current_page}
          lastPage={data.meta.last_page}
          onPageChange={tableState.setPage}
        />
      )}

      {/* Форма загрузки */}
      <UploadDocumentSheet
        open={uploadOpen}
        onOpenChange={setUploadOpen}
        onSubmit={handleUploadSubmit}
        isSubmitting={uploadMutation.isPending}
        roles={roles}
        organizations={organizations}
        isSuperAdmin={isSuperAdmin}
        userTenantId={currentUser?.tenant_id}
      />

      {/* Форма редактирования */}
      <DocumentFormSheet
        open={editOpen}
        onOpenChange={setEditOpen}
        document={selectedDocument}
        onSubmit={handleEditSubmit}
        onDelete={handleDelete}
        isSubmitting={updateMutation.isPending}
        roles={roles}
        isSuperAdmin={isSuperAdmin}
      />

      {/* Диалог подтверждения удаления */}
      <DeleteDocumentDialog
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
        document={selectedDocument}
        onConfirm={handleConfirmDelete}
        isDeleting={deleteMutation.isPending}
      />
    </div>
  );
}
