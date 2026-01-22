# Admin Panel Implementation Roadmap

## Референсы
- **Дизайн**: `docs/admin_mockup.html`
- **API Specs**: `docs/specs/admin/`
- **Skill**: `.agent/skills/admin-react/SKILL.md`
- **Планы**: `docs/implementations/admin/00-07_*.md`

---

## Фаза 1: Core Setup ✅
> Базовая конфигурация проекта

- [x] **1.1 Установка зависимостей**
  - [x] React Router, TanStack Query, Redux Toolkit
  - [x] shadcn/ui + Tailwind 4
  - [x] Axios
  - [x] ESLint plugins, Prettier

- [x] **1.2 Структура папок**
  - [x] Создать `src/app/`, `src/components/`, `src/features/`, `src/lib/`, `src/hooks/`

- [x] **1.3 Tailwind + Theme**
  - [x] Настроить `tailwind.config.ts`
  - [x] Создать `globals.css` с цветами из mockup

- [x] **1.4 shadcn/ui init**
  - [x] Добавить базовые компоненты: Button, Card, Input, Table, Badge, Sheet, ScrollArea

---

## Фаза 2: Layout & Navigation ✅
> Воспроизведение layout из mockup

- [x] **2.1 AppLayout**
  - [x] Создать `components/layout/AppLayout.tsx`
  - [x] Sidebar + Main content area

- [x] **2.2 Sidebar**
  - [x] Навигация с секциями (Контент, Управление, Интеграции, Доступы)
  - [x] Active state с glow эффектом
  - [x] Profile dropdown внизу

- [x] **2.3 Header**
  - [x] Breadcrumbs
  - [x] Search input (glass style)
  - [x] Notifications button

- [x] **2.4 Background Effects**
  - [x] `GradientBackground.tsx` (radial circles)
  - [x] `ParticlesCanvas.tsx` (animated particles)

- [x] **2.5 Mobile Navigation**
  - [x] MobileNav с Drawer
  - [x] Адаптивный header

---

## Фаза 3: Auth & API ✅
> Аутентификация и HTTP клиент

- [x] **3.1 Axios Instance**
  - [x] `lib/api.ts` с CSRF interceptor

- [x] **3.2 Redux Store**
  - [x] `app/store.ts`
  - [x] `features/auth/authSlice.ts`

- [x] **3.3 Login Page**
  - [x] Форма email/password
  - [x] Sanctum flow (CSRF → login)

- [x] **3.4 Protected Routes**
  - [x] `RequireAuth` component
  - [x] `RequireSuperAdmin` component

---

## Фаза 4: Common Components ✅
> Переиспользуемые компоненты

- [x] **4.1 DataTable**
  - [x] Sortable headers
  - [x] Row actions
  - [x] Mobile card view

- [x] **4.2 Pagination**
  - [x] Page numbers + prev/next

- [x] **4.3 StatCard**
  - [x] Glass style, icon, value

- [x] **4.4 SearchInput**
  - [x] Debounced input
  - [x] Glass style

- [x] **4.5 StatusBadge**
  - [x] Status badges (success, warning, error, info)

---

## Фаза 5: Feature Modules
> Реализация каждого модуля

- [x] **5.1 Dashboard** → `01_dashboard.md` ✅
- [x] **5.2 Organizations** → `02_organizations.md` ✅
- [x] **5.3 Users** → `03_users.md` ✅
- [x] **5.4 Chat History** → `04_chat_history.md` ✅ (frontend only, backend TODO)
- [x] **5.5 Documents** → `05_documents.md` ✅ (frontend only, backend TODO)
- [ ] **5.6 Integrations** → `06_integrations.md`
- [ ] **5.7 Access Control** → `07_access_control.md`

---

## Фаза 6: Polish & Testing

- [x] **6.1 Responsive design** (mobile navigation, card tables)
- [ ] **6.2 Error handling (toast notifications)**
- [x] **6.3 Loading states / skeletons**
- [ ] **6.4 WebSocket integration** (document updates)
- [ ] **6.5 Final review against mockup**

---

## Фаза 7: Backend Integration (TODO)
> Подключение frontend к реальному API

- [ ] **7.1 Chat History Backend**
  - [ ] Миграция БД (chats table) или виртуальная группировка
  - [ ] Admin API Controller
  - [ ] Переключить `USE_MOCK = false`
  - Смотреть: `implementations/admin/chat-history.md`

- [ ] **7.2 Documents Backend**
  - [ ] Admin API для документов
  - [ ] Переключить `USE_MOCK = false`

- [ ] **7.3 Integrations Backend**
  - [ ] Telegram settings API
  - [ ] LLM config API

- [ ] **7.4 Access Control Backend**
  - [ ] Roles CRUD API
  - [ ] Permissions API
