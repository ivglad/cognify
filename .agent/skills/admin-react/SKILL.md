---
name: admin-react
description: Разработка административной панели в `admin/` (React 19). Используйте, когда задача относится к страницам/компонентам админки, роутам `/dashboard/*`, API-хукам, TanStack Query, Redux Toolkit, и интеграции с backend `/api/admin/*`.
---

# Admin Panel Development (React)

## 1. Стек

- React `19.x`
- TypeScript `5.9`
- Vite `7.x`
- `react-router-dom` `7.x` (basename `/dashboard`)
- `@tanstack/react-query` `5.x`
- Redux Toolkit + React Redux
- Axios
- TailwindCSS `4.x`
- Radix UI + shadcn-подход для UI-компонентов

## 2. Архитектура `admin/src`

- `app/` — bootstrap приложения (`providers`, `routes`, `store`).
- `components/` — layout/shared/ui.
- `features/` — feature-модули (dashboard, users, organizations, integrations и т.д.).
- `hooks/` — переиспользуемые React hooks.
- `lib/` — инфраструктурные утилиты (`api.ts`, `utils`).
- `styles/` — глобальные стили.

## 3. Роутинг и доступ

- Роуты определены в `admin/src/app/routes.tsx`.
- Используются guard-компоненты `RequireAuth`, `RequireSuperAdmin`.
- Не ломайте `basename="/dashboard"` и переходы вида `/dashboard/auth`.

## 4. Работа с API

- Общий axios-клиент: `admin/src/lib/api.ts`.
- Токен: `Authorization: Bearer ...` из `localStorage`.
- На `401` выполняется очистка токена и редирект на `/dashboard/auth`.
- Контракты backend: `/api/admin/*` (Laravel).

## 5. TanStack Query + Redux

- Server state: TanStack Query (`queryKey`, `invalidateQueries`, optimistic-safe updates).
- App/global state: Redux Toolkit (`auth`, `aiChat` и др.).
- Не храните в Redux данные, которые лучше живут в Query cache.

## 6. Правила реализации

- Компоненты: `PascalCase.tsx`, строгая типизация пропсов/DTO.
- Feature-first подход: UI + API + types рядом в `features/<name>/`.
- Не смешивайте бизнес-логику API с layout-компонентами.
- Для таблиц и списков явно обрабатывайте `loading/empty/error` состояния.
- Избегайте неявных `any` и хрупких приведений типов.

## 7. Производительность и UX

- Минимизируйте лишние re-render (`memo`, стабильные callbacks при необходимости).
- Разделяйте тяжёлые блоки на подкомпоненты.
- При действиях mutation показывайте пользователю итог (toast/label/state).

## 8. Проверка перед завершением

```bash
cd admin
npm run lint
npm run build
```
