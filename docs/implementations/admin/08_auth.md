# 08. Auth Implementation Plan

## Обзор
Аутентификация через Laravel Sanctum (SPA mode). Форма входа, проверка сессии, защита маршрутов.

---

## Auth Flow (Laravel Sanctum SPA)

```mermaid
sequenceDiagram
    participant Browser
    participant React
    participant Laravel
    
    Browser->>Laravel: GET /sanctum/csrf-cookie
    Laravel-->>Browser: Set XSRF-TOKEN cookie
    Browser->>Laravel: POST /api/admin/login {email, password}
    Laravel-->>Browser: 200 OK + Set session cookie
    Browser->>Laravel: GET /api/admin/user (with cookies)
    Laravel-->>Browser: User data
```

---

## API Endpoints

### 1. CSRF Cookie
```
GET /sanctum/csrf-cookie
```
Устанавливает XSRF-TOKEN в cookies.

### 2. Login
```
POST /api/admin/login
Content-Type: application/json

{
  "email": "admin@example.com",
  "password": "password"
}
```

**Response (Success)**:
```json
{
  "success": true,
  "data": {
    "user": {
      "id": 1,
      "name": "Admin",
      "email": "admin@example.com",
      "tenant_id": 1,
      "is_super_admin": false,
      "is_approved": true,
      "roles": [{ "id": 1, "name": "admin" }]
    }
  }
}
```

**Response (Error 401)**:
```json
{
  "success": false,
  "message": "Неверные учетные данные",
  "code": "INVALID_CREDENTIALS"
}
```

**Response (Error 403 - Not Approved)**:
```json
{
  "success": false,
  "message": "Ваш аккаунт ожидает подтверждения",
  "code": "NOT_APPROVED"
}
```

### 3. Current User
```
GET /api/admin/user
```
Возвращает текущего аутентифицированного пользователя.

### 4. Logout
```
POST /api/admin/logout
```
Завершает сессию.

---

## Компоненты

### Файлы
| Файл | Описание |
|------|----------|
| `features/auth/LoginPage.tsx` | Страница входа |
| `features/auth/api/useAuth.ts` | Auth hooks (login, logout, me) |
| `features/auth/components/LoginForm.tsx` | Форма входа |
| `features/auth/components/RequireAuth.tsx` | HOC защиты маршрутов |
| `features/auth/components/RequireSuperAdmin.tsx` | HOC для Super Admin |

---

## Login Page UI

### Дизайн (Liquid Glass)
```
┌─────────────────────────────────────────────┐
│           [Gradient Background]              │
│                                             │
│    ┌─────────────────────────────────┐      │
│    │       glass-panel               │      │
│    │                                 │      │
│    │     🔷 Docwise Admin            │      │
│    │                                 │      │
│    │  ┌───────────────────────────┐  │      │
│    │  │ Email                     │  │      │
│    │  └───────────────────────────┘  │      │
│    │                                 │      │
│    │  ┌───────────────────────────┐  │      │
│    │  │ Пароль          👁        │  │      │
│    │  └───────────────────────────┘  │      │
│    │                                 │      │
│    │  [═══════ Войти ═══════════]   │      │
│    │                                 │      │
│    └─────────────────────────────────┘      │
│                                             │
└─────────────────────────────────────────────┘
```

### Стилизация
- Фон: gradient circles (из mockup)
- Карточка: `.glass-panel rounded-3xl`
- Инпуты: `.glass-input`
- Кнопка: `.btn-primary w-full`

---

## API Hooks

```tsx
// features/auth/api/useAuth.ts
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { useAppDispatch } from '@/app/store';
import { setUser, logout as logoutAction, setLoading } from '../authSlice';

interface LoginCredentials {
  email: string;
  password: string;
}

export function useLogin() {
  const dispatch = useAppDispatch();
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (credentials: LoginCredentials) => {
      // 1. Get CSRF cookie
      await api.get('/sanctum/csrf-cookie');
      // 2. Login
      const response = await api.post('/api/admin/login', credentials);
      return response.data;
    },
    onSuccess: (data) => {
      dispatch(setUser(data.data.user));
      queryClient.invalidateQueries({ queryKey: ['auth'] });
    },
  });
}

export function useLogout() {
  const dispatch = useAppDispatch();
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => api.post('/api/admin/logout'),
    onSuccess: () => {
      dispatch(logoutAction());
      queryClient.clear();
    },
  });
}

export function useCurrentUser() {
  const dispatch = useAppDispatch();

  return useQuery({
    queryKey: ['auth', 'user'],
    queryFn: async () => {
      const response = await api.get('/api/admin/user');
      dispatch(setUser(response.data.data));
      return response.data.data;
    },
    retry: false,
    staleTime: Infinity,
  });
}
```

---

## Protected Routes

```tsx
// features/auth/components/RequireAuth.tsx
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAppSelector } from '@/app/store';
import { selectIsAuthenticated, selectIsLoading } from '../authSlice';

export function RequireAuth() {
  const isAuthenticated = useAppSelector(selectIsAuthenticated);
  const isLoading = useAppSelector(selectIsLoading);
  const location = useLocation();

  if (isLoading) {
    return <LoadingScreen />;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return <Outlet />;
}
```

```tsx
// features/auth/components/RequireSuperAdmin.tsx
import { Navigate, Outlet } from 'react-router-dom';
import { useAppSelector } from '@/app/store';
import { selectIsSuperAdmin } from '../authSlice';

export function RequireSuperAdmin() {
  const isSuperAdmin = useAppSelector(selectIsSuperAdmin);

  if (!isSuperAdmin) {
    return <Navigate to="/" replace />;
  }

  return <Outlet />;
}
```

---

## Routes Configuration

```tsx
// app/routes.tsx
import { Routes, Route, Navigate } from 'react-router-dom';
import { LoginPage } from '@/features/auth/LoginPage';
import { RequireAuth } from '@/features/auth/components/RequireAuth';
import { RequireSuperAdmin } from '@/features/auth/components/RequireSuperAdmin';
import { AppLayout } from '@/components/layout/AppLayout';

export function AppRoutes() {
  return (
    <Routes>
      {/* Public */}
      <Route path="/login" element={<LoginPage />} />

      {/* Protected */}
      <Route element={<RequireAuth />}>
        <Route element={<AppLayout />}>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/documents" element={<DocumentsPage />} />
          <Route path="/chat-history" element={<ChatHistoryPage />} />
          <Route path="/users" element={<UsersPage />} />

          {/* Super Admin Only */}
          <Route element={<RequireSuperAdmin />}>
            <Route path="/organizations" element={<OrganizationsPage />} />
          </Route>

          <Route path="/integrations/telegram" element={<TelegramBotsPage />} />
          <Route path="/integrations/llm" element={<LlmModelsPage />} />
          <Route path="/access/roles" element={<RolesPage />} />
          <Route path="/access/permissions" element={<PermissionsPage />} />
        </Route>
      </Route>

      {/* Fallback */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
```

---

## Session Init (App Bootstrap)

```tsx
// App.tsx или app/providers.tsx
import { useEffect } from 'react';
import { useCurrentUser } from '@/features/auth/api/useAuth';
import { useAppDispatch } from '@/app/store';
import { setLoading } from '@/features/auth/authSlice';

function AuthBootstrap({ children }) {
  const dispatch = useAppDispatch();
  const { isLoading, isError } = useCurrentUser();

  useEffect(() => {
    if (!isLoading) {
      dispatch(setLoading(false));
    }
  }, [isLoading, dispatch]);

  if (isLoading) {
    return <LoadingScreen />;
  }

  return children;
}
```

---

## Валидация формы

| Поле | Правила |
|------|---------|
| `email` | required, email format |
| `password` | required, min 6 chars |

---

## Error States

| Код | Сообщение | UI |
|-----|-----------|-----|
| `INVALID_CREDENTIALS` | Неверный email или пароль | Toast error |
| `NOT_APPROVED` | Аккаунт ожидает подтверждения | Alert warning |
| `NETWORK_ERROR` | Ошибка сети | Toast error |
