# Admin Panel Implementation Roadmap

## Референсы
- **Дизайн**: `docs/admin_mockup.html`
- **API Specs**: `docs/specs/admin/`
- **Skill**: `.agent/skills/admin-react/SKILL.md`
- **Планы**: `docs/implementations/admin/00-07_*.md`

---

## Фаза 1: Core Setup
> Базовая конфигурация проекта

- [/] **1.1 Установка зависимостей**
  - [ ] React Router, TanStack Query, Redux Toolkit
  - [ ] shadcn/ui + Tailwind 4
  - [ ] Axios, laravel-echo, pusher-js
  - [ ] ESLint plugins, Prettier
  - Смотреть: `00_core.md` → "Зависимости"

- [ ] **1.2 Структура папок**
  - [ ] Создать `src/app/`, `src/components/`, `src/features/`, `src/lib/`, `src/hooks/`
  - Смотреть: `00_core.md` → "Файловая структура"

- [ ] **1.3 Tailwind + Theme**
  - [ ] Настроить `tailwind.config.ts`
  - [ ] Создать `globals.css` с цветами из mockup
  - Смотреть: `admin_mockup.html` → CSS variables

- [ ] **1.4 shadcn/ui init**
  - [ ] `npx shadcn@latest init`
  - [ ] Добавить базовые компоненты: Button, Card, Input, Table, Badge, Sheet

---

## Фаза 2: Layout & Navigation
> Воспроизведение layout из mockup

- [ ] **2.1 AppLayout**
  - [ ] Создать `components/layout/AppLayout.tsx`
  - [ ] Sidebar + Main content area
  - Смотреть: `admin_mockup.html` → aside + main

- [ ] **2.2 Sidebar**
  - [ ] Навигация с секциями (Контент, Управление, Интеграции, Доступы)
  - [ ] Active state с glow эффектом
  - [ ] Profile dropdown внизу
  - Смотреть: `admin_mockup.html` → nav, `.nav-active`

- [ ] **2.3 Header**
  - [ ] Breadcrumbs
  - [ ] Search input (glass style)
  - [ ] Notifications button
  - Смотреть: `admin_mockup.html` → header

- [ ] **2.4 Background Effects**
  - [ ] `GradientBackground.tsx` (radial circles)
  - [ ] `ParticlesCanvas.tsx` (animated particles)
  - Смотреть: `admin_mockup.html` → `.g-circle-*`, `<script>` particles

---

## Фаза 3: Auth & API
> Аутентификация и HTTP клиент → **`08_auth.md`**

- [ ] **3.1 Axios Instance**
  - [ ] `lib/api.ts` с CSRF interceptor
  - Смотреть: `00_core.md` → "API Client"

- [ ] **3.2 Redux Store**
  - [ ] `app/store.ts`
  - [ ] `features/auth/authSlice.ts`
  - Смотреть: `00_core.md` → "Auth Slice"

- [ ] **3.3 Login Page**
  - [ ] Форма email/password
  - [ ] Sanctum flow (CSRF → login)
  - Смотреть: `00_overview.md` → "Authentication"

- [ ] **3.4 Protected Routes**
  - [ ] `RequireAuth` component
  - [ ] `RequireSuperAdmin` component
  - Смотреть: `00_core.md` → "Protected Routes"

---

## Фаза 4: Common Components
> Переиспользуемые компоненты

- [ ] **4.1 DataTable**
  - [ ] Sortable headers
  - [ ] Row actions
  - Смотреть: `admin_mockup.html` → table

- [ ] **4.2 Pagination**
  - [ ] Page numbers + prev/next
  - Смотреть: API specs → `meta.current_page, last_page`

- [ ] **4.3 StatCard**
  - [ ] Glass style, icon, value
  - Смотреть: `admin_mockup.html` → stats cards

- [ ] **4.4 SearchInput**
  - [ ] Debounced input
  - [ ] Glass style

- [ ] **4.5 Badges**
  - [ ] Status badges (green, amber, red, blue)
  - Смотреть: `admin_mockup.html` → `.bg-green-500/10`

---

## Фаза 5: Feature Modules
> Реализация каждого модуля

- [ ] **5.1 Dashboard** → `01_dashboard.md`
- [ ] **5.2 Organizations** → `02_organizations.md`
- [ ] **5.3 Users** → `03_users.md`
- [ ] **5.4 Chat History** → `04_chat_history.md`
- [ ] **5.5 Documents** → `05_documents.md`
- [ ] **5.6 Integrations** → `06_integrations.md`
- [ ] **5.7 Access Control** → `07_access_control.md`

---

## Фаза 6: Polish & Testing

- [ ] **6.1 Responsive design**
- [ ] **6.2 Error handling (toast notifications)**
- [ ] **6.3 Loading states / skeletons**
- [ ] **6.4 WebSocket integration** (document updates)
- [ ] **6.5 Final review against mockup**
