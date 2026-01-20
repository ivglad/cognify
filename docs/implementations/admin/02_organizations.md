# 02. Organizations Implementation Plan

## Обзор
CRUD организаций (Tenants). **Только для Super Admin**.

---

## Компоненты

### Структура
```
OrganizationsPage
├── PageHeader (title + "Создать" button)
├── SearchInput
├── DataTable
│   └── Columns: ID, Название, Slug, Пользователей, Активна, Дата
└── Pagination
```

### Файлы
| Файл | Описание |
|------|----------|
| `features/organizations/OrganizationsPage.tsx` | Список |
| `features/organizations/OrganizationForm.tsx` | Форма создания/редактирования |
| `features/organizations/api/useOrganizations.ts` | CRUD hooks |
| `features/organizations/components/OrganizationsTable.tsx` | Таблица |
| `features/organizations/types/index.ts` | Типы |

---

## API Hooks

```tsx
// api/useOrganizations.ts
export function useOrganizations(params: ListParams) {
  return useQuery({
    queryKey: ['organizations', 'list', params],
    queryFn: () => api.get('/admin/tenants', { params }),
  });
}

export function useCreateOrganization() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: CreateTenantDto) => api.post('/admin/tenants', data),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['organizations'] }),
  });
}

export function useUpdateOrganization() { ... }
export function useDeleteOrganization() { ... }
```

---

## Таблица (колонки)

| Колонка | Тип | Sortable | Searchable |
|---------|-----|----------|------------|
| ID | number | ✓ | |
| Название | string | ✓ | ✓ |
| Slug | string | | ✓ |
| Пользователей | number (computed) | ✓ | |
| Активна | boolean (badge) | | |
| Создана | datetime | ✓ | |
| Actions | Edit, Delete | | |

---

## Форма

### Поля
| Поле | Тип | Валидация |
|------|-----|-----------|
| `name` | Input | required, max:255 |
| `slug` | Input | required, unique, max:255 |
| `is_active` | Switch | default: true |

### UI
```tsx
<Sheet>
  <SheetContent>
    <SheetHeader>
      <SheetTitle>Новая организация</SheetTitle>
    </SheetHeader>
    <form onSubmit={handleSubmit}>
      <Input name="name" label="Название" />
      <Input name="slug" label="Slug" />
      <Switch name="is_active" label="Активна" />
      <Button type="submit">Сохранить</Button>
    </form>
  </SheetContent>
</Sheet>
```

---

## Access Control
```tsx
// Route-level protection
<Route path="/organizations" element={<RequireSuperAdmin><OrganizationsPage /></RequireSuperAdmin>} />
```
