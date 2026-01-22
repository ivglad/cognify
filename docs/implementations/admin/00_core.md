# 00. Core Implementation Plan

## Обзор
Базовые компоненты и инфраструктура React-приложения админки.

---

## 1. Project Setup

### Инициализация
```bash
npx create-vite@latest admin --template react-ts
cd admin
npm install
```

### Зависимости
```bash
# Core
npm install react-router-dom @tanstack/react-query axios

# State
npm install @reduxjs/toolkit react-redux

# UI
npx shadcn@latest init
npm install tailwindcss @tailwindcss/vite

# WebSocket
npm install laravel-echo pusher-js

# Utils
npm install clsx tailwind-merge date-fns

# Linting & Formatting
npm install -D eslint @eslint/js eslint-plugin-react eslint-plugin-react-hooks @typescript-eslint/eslint-plugin @typescript-eslint/parser
npm install -D prettier prettier-plugin-tailwindcss
```

---

## 2. Layout (по admin_mockup.html)

### Компоненты Layout

| Компонент | Путь | Описание |
|-----------|------|----------|
| `AppLayout` | `components/layout/AppLayout.tsx` | Главный layout с sidebar и main area |
| `Sidebar` | `components/layout/Sidebar.tsx` | Навигационная панель слева |
| `Header` | `components/layout/Header.tsx` | Top bar с breadcrumbs, search, actions |
| `ProfileDropdown` | `components/layout/ProfileDropdown.tsx` | Меню профиля |

### Sidebar Navigation Structure
```tsx
const navigation = [
  { name: 'Дашборд', href: '/', icon: HomeIcon },
  { section: 'Контент' },
  { name: 'Документы', href: '/documents', icon: DocumentTextIcon },
  { name: 'История чатов', href: '/chat-history', icon: ChatBubbleIcon },
  { section: 'Управление' },
  { name: 'Организации', href: '/organizations', icon: BuildingOfficeIcon },
  { name: 'Пользователи', href: '/users', icon: UsersIcon },
  { section: 'Интеграции' },
  { name: 'Telegram', href: '/integrations/telegram', icon: PaperAirplaneIcon },
  { name: 'LLM Модели', href: '/integrations/llm', icon: CpuChipIcon },
  { section: 'Доступы' },
  { name: 'Роли', href: '/access/roles', icon: ShieldCheckIcon },
  { name: 'Разрешения', href: '/access/permissions', icon: KeyIcon },
];
```

### Стилизация (Liquid Glass)
Из mockup:
```css
.glass-panel {
  background: rgba(38, 38, 38, 0.4);
  backdrop-filter: blur(16px);
  border: 1px solid rgba(255, 255, 255, 0.1);
  box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
  border-radius: 2rem;
}

.nav-active {
  background: rgba(34, 158, 217, 0.15);
  color: #5bbbf2;
  border: 1px solid rgba(34, 158, 217, 0.3);
}
```

---

## 3. Theme & Colors

### Цветовая палитра (из mockup)
```css
:root {
  --color-dark-900: #111111;
  --color-dark-800: #1b1b1c;
  --color-dark-700: #262626;
  --color-primary-400: #5bbbf2;
  --color-primary-500: #229ED9;
  --color-primary-600: #1b7eb0;
}
```

### Tailwind Config
```ts
// tailwind.config.ts
export default {
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        dark: { 900: '#111111', 800: '#1b1b1c', 700: '#262626' },
        primary: { 400: '#5bbbf2', 500: '#229ED9', 600: '#1b7eb0' },
      },
      fontFamily: { sans: ['Montserrat', 'sans-serif'] },
    },
  },
};
```

---

## 4. Authentication

### Auth Flow
1. GET `/sanctum/csrf-cookie`
2. POST `/api/admin/login` { email, password }
3. Redirect to Dashboard
4. Store user in Redux

### Auth Slice
```tsx
// features/auth/authSlice.ts
interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  selectedTenantId: number | null; // Для Super Admin
}
```

### Protected Routes
```tsx
// app/routes.tsx
<Route element={<RequireAuth />}>
  <Route path="/" element={<DashboardPage />} />
  <Route path="/users" element={<UsersPage />} />
  ...
</Route>
```

---

## 5. API Client

### Axios Instance
```tsx
// lib/api.ts
export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
  withCredentials: true,
});

// CSRF interceptor
api.interceptors.request.use((config) => {
  const token = getCookie('XSRF-TOKEN');
  if (token) config.headers['X-XSRF-TOKEN'] = decodeURIComponent(token);
  return config;
});

// Error interceptor
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      store.dispatch(logout());
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);
```

---

## 6. Common Components

| Компонент | shadcn | Описание |
|-----------|--------|----------|
| `DataTable` | Table + custom | Таблица с сортировкой и пагинацией |
| `Pagination` | Pagination | Пагинация |
| `SearchInput` | Input | Поле поиска с debounce |
| `StatCard` | Card | Карточка статистики |
| `Badge` | Badge | Статус-бейджи |
| `ConfirmDialog` | AlertDialog | Подтверждение удаления |
| `Toast` | Toast | Уведомления |

### Pagination Component
```tsx
interface PaginationProps {
  currentPage: number;
  lastPage: number;
  onPageChange: (page: number) => void;
}
```

### DataTable + useTableState Hook
```tsx
function useTableState<TFilters>(defaults: TFilters) {
  const [page, setPage] = useState(1);
  const [perPage, setPerPage] = useState(15);
  const [sort, setSort] = useState('-created_at');
  const [search, setSearch] = useState('');
  const [filters, setFilters] = useState<TFilters>(defaults);
  
  return { page, perPage, sort, search, filters, setPage, setSort, setSearch, setFilters };
}
```

---

## 7. Background Effects (из mockup)

### Radial Gradient Circles
```tsx
// components/layout/GradientBackground.tsx
export function GradientBackground() {
  return (
    <div className="gradient-bg">
      <div className="g-circle g-circle-1" />
      <div className="g-circle g-circle-2" />
      <div className="g-circle g-circle-3" />
      <div className="g-circle g-circle-4" />
      <div className="g-circle g-circle-5" />
      <div className="g-circle g-circle-sidebar" />
    </div>
  );
}
```

### CSS стили (radial gradients)
```css
.g-circle {
  position: absolute;
  border-radius: 50%;
  filter: blur(100px);
  opacity: 0.5;
  will-change: transform;
}

.g-circle-1 {
  background: radial-gradient(circle, #1b7eb0 0%, transparent 70%);
  width: 600px; height: 600px;
  top: -10%; left: -10%;
  animation: float-circle-1 20s infinite ease-in-out;
}

.g-circle-2 {
  background: radial-gradient(circle, #229ED9 0%, transparent 70%);
  width: 800px; height: 800px;
  top: 30%; right: -20%;
  opacity: 0.4;
  animation: float-circle-2 25s infinite ease-in-out;
}

.g-circle-3 {
  background: radial-gradient(circle, #5bbbf2 0%, transparent 70%);
  width: 500px; height: 500px;
  bottom: -10%; left: 20%;
  animation: float-circle-3 18s infinite ease-in-out;
}

.g-circle-4 {
  background: radial-gradient(circle, #229ED9 0%, transparent 70%);
  width: 450px; height: 450px;
  top: 5%; right: 10%;
  opacity: 0.35;
  animation: float-circle-4 22s infinite ease-in-out;
}

.g-circle-5 {
  background: radial-gradient(circle, #1b7eb0 0%, transparent 70%);
  width: 550px; height: 550px;
  bottom: 5%; right: -5%;
  opacity: 0.4;
  animation: float-circle-5 24s infinite ease-in-out;
}

.g-circle-sidebar {
  background: radial-gradient(ellipse at center, rgba(34, 158, 217, 0.6) 0%, transparent 70%);
  width: 500px; height: 800px;
  top: 10%; left: -150px;
  filter: blur(80px);
  animation: pulse-sidebar 8s infinite alternate ease-in-out;
}

@keyframes float-circle-1 {
  0%, 100% { transform: translate(0, 0) scale(1); }
  50% { transform: translate(30px, 20px) scale(1.1); }
}
/* ... аналогичные keyframes для остальных */
```

### Particles Canvas
```tsx
// components/layout/ParticlesCanvas.tsx
// Canvas с анимированными частицами (из mockup script)
```

---

## 8. Файловая структура

```
admin/src/
├── app/
│   ├── store.ts
│   ├── routes.tsx
│   └── providers.tsx
├── components/
│   ├── ui/              # shadcn
│   ├── layout/
│   │   ├── AppLayout.tsx
│   │   ├── Sidebar.tsx
│   │   ├── Header.tsx
│   │   ├── GradientBackground.tsx
│   │   └── ParticlesCanvas.tsx
│   └── shared/
│       ├── DataTable.tsx
│       ├── Pagination.tsx
│       ├── SearchInput.tsx
│       └── StatCard.tsx
├── features/
│   ├── auth/
│   ├── dashboard/
│   ├── users/
│   ├── organizations/
│   ├── documents/
│   ├── chat-history/
│   ├── integrations/
│   └── access-control/
├── hooks/
│   ├── useTableState.ts
│   └── useDebounce.ts
├── lib/
│   ├── api.ts
│   ├── echo.ts
│   └── utils.ts
├── types/
│   └── index.ts
└── styles/
    └── globals.css
```
