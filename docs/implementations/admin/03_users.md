# 03. Users Implementation Plan

## Обзор
CRUD пользователей с RBAC и tenant-scoping.

---

## Компоненты

### Структура
```
UsersPage
├── PageHeader (title + tenant filter (Super Admin) + "Создать")
├── SearchInput
├── DataTable
│   └── Columns: Имя, Email, Одобрен, Роли, Верифицирован, Дата
└── Pagination
```

### Файлы
| Файл | Описание |
|------|----------|
| `features/users/UsersPage.tsx` | Список |
| `features/users/UserFormPage.tsx` | Создание/редактирование |
| `features/users/api/useUsers.ts` | CRUD hooks |
| `features/users/api/useRoles.ts` | Справочник ролей |
| `features/users/components/UsersTable.tsx` | Таблица |
| `features/users/components/RolesSelect.tsx` | Multi-select ролей |

---

## API Hooks

```tsx
export function useUsers(params: UsersParams) {
  return useQuery({
    queryKey: ['users', 'list', params],
    queryFn: () => api.get('/admin/users', { params }),
  });
}

export function useUser(id: number) {
  return useQuery({
    queryKey: ['users', id],
    queryFn: () => api.get(`/admin/users/${id}`),
    enabled: !!id,
  });
}

export function useAvailableRoles(tenantId?: number) {
  return useQuery({
    queryKey: ['users', 'roles', tenantId],
    queryFn: () => api.get('/admin/users/roles', { params: { tenant_id: tenantId } }),
  });
}
```

---

## Таблица (колонки)

| Колонка | Тип | Actions |
|---------|-----|---------|
| Имя | string (searchable) | |
| Email | string (searchable) | |
| Одобрен | Toggle (is_approved) | Inline toggle |
| Роли | Badge[] | |
| Верифицирован | datetime | |
| Дата | datetime (sortable) | |
| Actions | Edit, Chat History, Delete | |

### Inline Toggle (is_approved)
```tsx
// Disabled если user.is_super_admin или hasRole('admin')
<Switch 
  checked={user.is_approved} 
  onCheckedChange={(v) => updateApproval(user.id, v)}
  disabled={user.is_super_admin || user.roles.some(r => r.name === 'admin')}
/>
```

---

## Форма

### Поля
| Поле | Тип | Валидация | Примечание |
|------|-----|-----------|------------|
| `name` | Input | required | |
| `email` | Input | required, email, unique | |
| `password` | Input | required (create), min:8 | Optional при update |
| `tenant_id` | Select | required (Super Admin) | Только Super Admin |
| `roles` | MultiSelect | | Фильтруется по tenant |
| `is_approved` | Switch | | |
| `is_super_admin` | Switch | | Только Super Admin видит |

### Логика tenant_id
```tsx
// Если currentUser.is_super_admin → показать Select
// Иначе → скрыть, использовать currentUser.tenant_id
```

---

## Action: Chat History
```tsx
// Переход на страницу истории чатов с фильтром user_id
<Button onClick={() => navigate(`/chat-history?user_id=${user.id}`)}>
  История чата
</Button>
```
