# 05. Documents Implementation Plan

## Обзор
Управление базой знаний с RAG-статусами и file upload.

---

## Компоненты

### Структура (из mockup)
```
DocumentsPage
├── PageHeader (title + description + "Загрузить файл" button)
├── StatsGrid (4 карточки мини)
│   ├── Всего файлов
│   ├── В обработке
│   ├── С ошибками
│   └── Проиндексировано
├── SearchInput
├── DataTable
│   └── Columns: Название (+ icon + size), Владелец, Статус RAG, Дата
└── Pagination

UploadSheet
├── Dropzone
├── NameInput
├── RolesSelect
└── SubmitButton
```

### Файлы
| Файл | Описание |
|------|----------|
| `features/documents/DocumentsPage.tsx` | Страница |
| `features/documents/api/useDocuments.ts` | CRUD hooks |
| `features/documents/components/DocumentsTable.tsx` | Таблица |
| `features/documents/components/UploadSheet.tsx` | Форма загрузки |
| `features/documents/components/DocumentIcon.tsx` | Иконка по типу файла |
| `features/documents/components/RagStatusBadge.tsx` | Badge статуса |
| `features/documents/hooks/useDocumentUpdates.ts` | WebSocket updates |

---

## API

```tsx
export function useDocuments(params: DocumentsParams) {
  return useQuery({
    queryKey: ['documents', 'list', params],
    queryFn: () => api.get('/admin/documents', { params }),
  });
}

export function useUploadDocument() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: FormData) => api.post('/admin/documents', data, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['documents'] }),
  });
}

export function useDeleteDocument() { ... }
```

---

## Таблица (колонки из mockup)

| Колонка | Тип | Описание |
|---------|-----|----------|
| Название | custom | Icon (по типу) + name + size |
| Владелец | user.name | Avatar + name |
| Статус RAG | rag_status (badge) | INDEXED / WAITING / ERROR |
| Дата | created_at | Сегодня, Вчера, или дата |
| Actions | Edit, Delete | |

### Document Row (из mockup)
```tsx
<tr className="hover:bg-white/5 transition cursor-pointer group">
  <td>
    <div className="flex items-center gap-4">
      <div className="w-10 h-10 rounded-xl bg-red-500/20 text-red-500 flex items-center justify-center">
        <DocumentIcon type={doc.mime_type} />
      </div>
      <div>
        <div className="text-white font-semibold group-hover:text-primary-400">{doc.name}</div>
        <div className="text-xs text-slate-500">{formatBytes(doc.size)}</div>
      </div>
    </div>
  </td>
  ...
</tr>
```

### RAG Status Badge
```tsx
const statusConfig = {
  indexed: { label: 'INDEXED', class: 'bg-green-500/10 text-green-400', dot: 'bg-green-400 shadow-glow' },
  queued: { label: 'WAITING', class: 'bg-amber-500/10 text-amber-400', dot: 'bg-amber-400 animate-pulse' },
  converted: { label: 'WAITING', class: 'bg-amber-500/10 text-amber-400', dot: 'bg-amber-400 animate-pulse' },
  chunked: { label: 'WAITING', class: 'bg-amber-500/10 text-amber-400', dot: 'bg-amber-400 animate-pulse' },
  embedded: { label: 'WAITING', class: 'bg-amber-500/10 text-amber-400', dot: 'bg-amber-400 animate-pulse' },
  retrying: { label: 'WAITING', class: 'bg-amber-500/10 text-amber-400', dot: 'bg-amber-400 animate-pulse' },
  error: { label: 'ERROR', class: 'bg-red-500/10 text-red-400', dot: 'bg-red-400' },
};
```

---

## Upload Form

### Dropzone
```tsx
import { useDropzone } from 'react-dropzone';

const { getRootProps, getInputProps, isDragActive } = useDropzone({
  accept: {
    'application/pdf': ['.pdf'],
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
    'text/plain': ['.txt'],
    'text/markdown': ['.md'],
    // ... other types
  },
  maxSize: 30 * 1024 * 1024, // 30MB
  onDrop: handleFileDrop,
});
```

### Fields
| Поле | Тип | Описание |
|------|-----|----------|
| `file` | Dropzone | Required |
| `name` | Input | Optional (auto from filename) |
| `tenant_id` | Select | Super Admin only |
| `roles` | MultiSelect | Ограничение доступа |

---

## Real-time Updates

```tsx
// hooks/useDocumentUpdates.ts
export function useDocumentUpdates(tenantId: number) {
  const queryClient = useQueryClient();

  useEffect(() => {
    echo.private(`tenant.${tenantId}`)
      .listen('DocumentIndexed', (e) => {
        queryClient.invalidateQueries({ queryKey: ['documents'] });
        toast.success(`Документ "${e.name}" проиндексирован`);
      })
      .listen('DocumentError', (e) => {
        queryClient.invalidateQueries({ queryKey: ['documents'] });
        toast.error(`Ошибка обработки: ${e.error}`);
      });
  }, [tenantId]);
}
```
