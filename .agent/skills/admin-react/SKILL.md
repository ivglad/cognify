---
name: admin-react
description: >
  Разработка Admin Panel на React. Стек: React 19, React Router 7, TanStack Query, 
  React-Redux, Axios, shadcn/ui, TailwindCSS 4, ESLint, Prettier. Используйте, когда 
  задача относится к `admin/`, административной панели, CRUD-интерфейсам, дашбордам, 
  или React-компонентам админки.
---

# Admin Panel Development (React)

## Стек технологий

| Категория | Технология | Версия |
|-----------|------------|--------|
| **UI Framework** | React | 19.x |
| **Routing** | React Router | 7.x |
| **Data Fetching** | TanStack Query (React Query) | 5.x |
| **State Management** | React-Redux + Redux Toolkit | 2.x |
| **HTTP Client** | Axios | 1.x |
| **UI Components** | shadcn/ui | latest |
| **Styling** | TailwindCSS | 4.x |
| **Icons** | Heroicons | 2.x |
| **Linting** | ESLint | 9.x (flat config) |
| **Formatting** | Prettier | 3.x |

## Структура проекта

```
admin/
├── src/
│   ├── app/                    # App-level конфигурация
│   │   ├── store.ts            # Redux store
│   │   ├── routes.tsx          # React Router конфигурация
│   │   └── providers.tsx       # Провайдеры (QueryClient, Redux, etc.)
│   ├── components/
│   │   ├── ui/                 # shadcn/ui компоненты
│   │   ├── layout/             # Layout компоненты (Sidebar, Header)
│   │   └── shared/             # Переиспользуемые компоненты
│   ├── features/               # Feature-based modules
│   │   ├── dashboard/
│   │   ├── users/
│   │   ├── organizations/
│   │   ├── documents/
│   │   ├── chat-history/
│   │   ├── integrations/
│   │   └── access-control/
│   ├── hooks/                  # Custom React hooks
│   ├── lib/                    # Утилиты и конфигурации
│   │   ├── api.ts              # Axios instance
│   │   ├── utils.ts            # Хелперы (cn, formatDate, etc.)
│   │   └── constants.ts
│   ├── types/                  # TypeScript типы
│   └── styles/                 # Глобальные стили
├── eslint.config.js            # ESLint flat config
├── prettier.config.js
├── tailwind.config.ts
├── tsconfig.json
└── vite.config.ts
```

## Правила разработки

### 1. Компоненты

- **Именование**: `PascalCase.tsx` (напр., `UserTable.tsx`).
- **Стиль**: Functional components + TypeScript.
- **Props**: Используйте `interface` для типизации пропсов.

```tsx
interface UserCardProps {
  user: User;
  onEdit?: (id: number) => void;
}

export function UserCard({ user, onEdit }: UserCardProps) {
  return (
    <Card>
      <CardHeader>{user.name}</CardHeader>
    </Card>
  );
}
```

### 2. TanStack Query (Data Fetching)

- Используйте `useQuery` для GET запросов.
- Используйте `useMutation` для POST/PUT/DELETE.
- Query keys: `['resource', id]` или `['resource', 'list', filters]`.

```tsx
// hooks/useUsers.ts
export function useUsers(params?: UsersParams) {
  return useQuery({
    queryKey: ['users', 'list', params],
    queryFn: () => api.get('/admin/users', { params }).then(r => r.data),
  });
}

export function useCreateUser() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: CreateUserDto) => api.post('/admin/users', data),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['users'] }),
  });
}
```

### 3. React-Redux (Global State)

Redux используется для:
- **Auth state** (текущий пользователь, токен).
- **UI state** (sidebar collapsed, theme).
- **Cross-feature state** (выбранный tenant для Super Admin).

```tsx
// features/auth/authSlice.ts
import { createSlice, PayloadAction } from '@reduxjs/toolkit';

interface AuthState {
  user: User | null;
  selectedTenantId: number | null;
}

const authSlice = createSlice({
  name: 'auth',
  initialState: { user: null, selectedTenantId: null } as AuthState,
  reducers: {
    setUser: (state, action: PayloadAction<User>) => {
      state.user = action.payload;
    },
    setTenant: (state, action: PayloadAction<number | null>) => {
      state.selectedTenantId = action.payload;
    },
  },
});
```

### 4. Axios (API Client)

```tsx
// lib/api.ts
import axios from 'axios';

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api',
  withCredentials: true, // Для Sanctum cookies
  headers: {
    'Accept': 'application/json',
    'Content-Type': 'application/json',
  },
});

// CSRF token interceptor
api.interceptors.request.use((config) => {
  const token = document.cookie
    .split('; ')
    .find(row => row.startsWith('XSRF-TOKEN='))
    ?.split('=')[1];
  if (token) {
    config.headers['X-XSRF-TOKEN'] = decodeURIComponent(token);
  }
  return config;
});
```

### 5. shadcn/ui

- Компоненты устанавливаются через CLI: `npx shadcn@latest add button`.
- Компоненты хранятся в `src/components/ui/`.
- Используйте `cn()` для условных классов.

```tsx
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';

<Button variant="destructive" className={cn('w-full', isLoading && 'opacity-50')}>
  Удалить
</Button>
```

### 6. TailwindCSS 4

- Конфигурация через CSS (`@theme`), не `tailwind.config.js`.
- Используйте утилитарные классы.
- Для темизации используйте CSS переменные.

```css
/* styles/globals.css */
@import "tailwindcss";

@theme {
  --color-primary: oklch(0.7 0.15 250);
  --color-background: oklch(0.98 0.01 250);
}
```

### 7. ESLint (Flat Config)

```js
// eslint.config.js
import js from '@eslint/js';
import react from 'eslint-plugin-react';
import reactHooks from 'eslint-plugin-react-hooks';
import typescript from '@typescript-eslint/eslint-plugin';

export default [
  js.configs.recommended,
  {
    plugins: { react, 'react-hooks': reactHooks, '@typescript-eslint': typescript },
    rules: {
      'react-hooks/rules-of-hooks': 'error',
      'react-hooks/exhaustive-deps': 'warn',
    },
  },
];
```

### 8. Prettier

```js
// prettier.config.js
export default {
  semi: true,
  singleQuote: true,
  trailingComma: 'es5',
  tabWidth: 2,
  printWidth: 100,
  plugins: ['prettier-plugin-tailwindcss'],
};
```

## API Integration

Все API эндпоинты описаны в `docs/specs/admin/`. Базовый URL: `/api/admin`.

| Модуль | Endpoint | Описание |
|--------|----------|----------|
| Dashboard | `/dashboard/stats` | Статистика |
| Organizations | `/tenants` | CRUD организаций |
| Users | `/users` | CRUD пользователей |
| Documents | `/documents` | Управление документами |
| Chat History | `/chat-histories` | История чатов |
| Integrations | `/integrations/*` | Telegram, LLM |
| Access | `/access/roles`, `/access/permissions` | RBAC |

## Feature Module Structure

Каждый feature-модуль содержит:

```
features/users/
├── api/                # API hooks (useUsers, useCreateUser)
├── components/         # UI компоненты модуля
├── hooks/              # Бизнес-логика hooks
├── types/              # Типы модуля
├── UserListPage.tsx    # Страница списка
├── UserEditPage.tsx    # Страница редактирования
└── index.ts            # Public exports
```

## WebSocket (Real-time)

Для real-time обновлений используется **Laravel Echo + pusher-js**.

### Установка

```bash
npm install laravel-echo pusher-js
```

### Конфигурация

```tsx
// lib/echo.ts
import Echo from 'laravel-echo';
import Pusher from 'pusher-js';

window.Pusher = Pusher;

export const echo = new Echo({
  broadcaster: 'reverb', // 'reverb' для Laravel Reverb, 'pusher' для Pusher/Soketi
  key: import.meta.env.VITE_REVERB_APP_KEY,
  wsHost: import.meta.env.VITE_REVERB_HOST || window.location.hostname,
  wsPort: import.meta.env.VITE_REVERB_PORT || 8080,
  wssPort: import.meta.env.VITE_REVERB_PORT || 443,
  forceTLS: import.meta.env.VITE_REVERB_SCHEME === 'https',
  enabledTransports: ['ws', 'wss'],
});
```

### Использование в компонентах

```tsx
// hooks/useDocumentUpdates.ts
import { useEffect } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { echo } from '@/lib/echo';

export function useDocumentUpdates(tenantId: number) {
  const queryClient = useQueryClient();

  useEffect(() => {
    const channel = echo.private(`tenant.${tenantId}`);

    channel
      .listen('DocumentIndexed', (e: { documentId: number }) => {
        queryClient.invalidateQueries({ queryKey: ['documents'] });
      })
      .listen('DocumentError', (e: { documentId: number; error: string }) => {
        // Показать toast с ошибкой
      });

    return () => {
      channel.stopListening('DocumentIndexed');
      channel.stopListening('DocumentError');
      echo.leave(`tenant.${tenantId}`);
    };
  }, [tenantId, queryClient]);
}
```

### ENV переменные

```env
VITE_REVERB_APP_KEY=your-app-key
VITE_REVERB_HOST=localhost
VITE_REVERB_PORT=8080
VITE_REVERB_SCHEME=http
```
