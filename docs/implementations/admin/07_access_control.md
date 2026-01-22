# 07. Access Control Implementation Plan

## Обзор
Управление ролями (Roles) и разрешениями (Permissions).
Две страницы под кластером "Доступы".

---

## Роутинг

```tsx
<Route path="/access">
  <Route path="roles" element={<RolesPage />} />
  <Route path="permissions" element={<PermissionsPage />} />
</Route>
```

---

# 1. Roles

## Компоненты
```
RolesPage
├── PageHeader (title + "Создать роль")
├── SearchInput
├── DataTable
│   └── Columns: Название, Организация*, Разрешений, Guard, Дата
└── Pagination

RoleFormSheet
├── NameInput
├── GuardInput (default: web)
├── TenantSelect (Super Admin)
└── PermissionsMultiSelect
```

### Файлы
| Файл | Описание |
|------|----------|
| `features/access-control/roles/RolesPage.tsx` | Список |
| `features/access-control/roles/api/useRoles.ts` | CRUD hooks |
| `features/access-control/roles/components/RolesTable.tsx` | Таблица |
| `features/access-control/roles/components/RoleFormSheet.tsx` | Форма |

## API
```tsx
export function useRoles(params: RolesParams) {
  return useQuery({
    queryKey: ['access', 'roles', params],
    queryFn: () => api.get('/admin/access/roles', { params }),
  });
}

export function useAvailablePermissions(tenantId?: number) {
  return useQuery({
    queryKey: ['access', 'permissions', 'available', tenantId],
    queryFn: () => api.get('/admin/access/permissions', { params: { tenant_id: tenantId } }),
  });
}

export function useCreateRole() { ... }
export function useUpdateRole() { ... }
export function useDeleteRole() { ... }
```

## Таблица

| Колонка | Тип | Примечание |
|---------|-----|------------|
| Название | name | searchable, sortable |
| Организация | tenant.name | Placeholder: "Глобальная". Super Admin only |
| Разрешений | permissions_count | computed |
| Guard | guard_name | toggleable, hidden by default |
| Дата | created_at | toggleable, hidden by default |
| Actions | Edit, Delete | |

## Форма

| Поле | Тип | Описание |
|------|-----|----------|
| `name` | Input | required |
| `guard_name` | Input | default: "web" |
| `tenant_id` | Select | Super Admin: можно выбрать или null (глобальная) |
| `permissions` | MultiSelect | Фильтр по tenant_id |

### Permissions MultiSelect
```tsx
// Permissions фильтруются по выбранному tenant_id роли
// Включает глобальные (tenant_id IS NULL) + тенанта
const filteredPermissions = permissions.filter(
  p => p.tenant_id === null || p.tenant_id === selectedTenantId
);
```

---

# 2. Permissions

## Компоненты
```
PermissionsPage
├── PageHeader (title + "Создать разрешение")
├── SearchInput
├── DataTable
│   └── Columns: Название, Организация*, Guard, Дата
└── Pagination

PermissionFormSheet
├── NameInput (dot notation: user.view)
├── GuardInput
└── TenantSelect (Super Admin)
```

### Файлы
| Файл | Описание |
|------|----------|
| `features/access-control/permissions/PermissionsPage.tsx` | Список |
| `features/access-control/permissions/api/usePermissions.ts` | CRUD |
| `features/access-control/permissions/components/PermissionsTable.tsx` | Таблица |
| `features/access-control/permissions/components/PermissionFormSheet.tsx` | Форма |

## Таблица

| Колонка | Тип | Примечание |
|---------|-----|------------|
| Название | name | searchable, sortable |
| Организация | tenant.name | Placeholder: "Глобальное". Super Admin only |
| Guard | guard_name | toggleable, hidden |
| Дата | created_at | toggleable, hidden |
| Actions | Edit, Delete | |

## Форма

| Поле | Тип | Описание |
|------|-----|----------|
| `name` | Input | required, dot notation |
| `guard_name` | Input | default: "web" |
| `tenant_id` | Select | Super Admin only |

---

## Shared Helpers

### Tenant Visibility Logic
```tsx
// Для колонки "Организация"
const isSuperAdmin = useSelector(selectIsSuperAdmin);

// В таблице
{isSuperAdmin && (
  <TableHead>Организация</TableHead>
)}

// В ячейке
{isSuperAdmin && (
  <TableCell>{role.tenant?.name || 'Глобальная'}</TableCell>
)}
```
