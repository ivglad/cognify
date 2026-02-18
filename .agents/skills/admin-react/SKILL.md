---
name: admin-react
description: Разработка административной панели в `admin/` (React 19). Используйте, когда задача относится к страницам и компонентам `/dashboard`, feature-модулям, API-хукам TanStack Query, Redux Toolkit, роутингу React Router и контрактам backend `/api/admin/*`.
---

# Admin Panel Development (React)

## 1. Стек и архитектура

- React `19`, TypeScript `5`, Vite `7`.
- React Router `7` с `basename="/dashboard"`.
- Server state: `@tanstack/react-query`.
- Global app state: Redux Toolkit (`auth`, `ai-chat` и т.п.).
- UI: TailwindCSS `4` + Radix/shadcn-стиль компонентов.

Структура `admin/src`:

- `app/` — providers, routes, store.
- `features/<feature>/` — API, UI, types одной доменной фичи.
- `components/shared` и `components/ui` — общие примитивы.
- `lib/api.ts` — единый HTTP-клиент.

## 2. Reuse-First workflow

1. Найди похожую реализацию в существующих `features/*`.
2. Переиспользуй общие примитивы из `components/shared` (`DataTable`, `SearchInput`, `Pagination`, `ViewModeToggle` и т.д.).
3. Добавляй новые API-вызовы через `features/<name>/api/*` на базе `lib/api.ts`.
4. Храни query cache в React Query; не дублируй эти данные в Redux.

## 3. Правила композиции

- Страница фичи должна координировать сценарий, но не содержать всю доменную логику внутри.
- Разделяй таблицы, формы, диалоги и утилитарные хуки по отдельным файлам.
- Выделяй типы/DTO в `features/<name>/types`.
- Соблюдай единый формат query keys и invalidation для каждой фичи.
- При росте файла до трудно обозримого состояния разделяй его на подкомпоненты и hooks.

## 4. Контракты и безопасность

- Не меняй payload/response `/api/admin/*` без проверки влияния на фичи админки.
- Учитывай роли и ограничения (`RequireAuth`, `RequireSuperAdmin`).
- На `401` сохраняй текущий сценарий очистки токена и редиректа на `/dashboard/auth`.

## 5. Консистентность UI

- Соблюдай существующий визуальный стиль и классы из текущих страниц/компонентов.
- Не добавляй новую UI-библиотеку без явной необходимости.
- Для однотипных действий используй уже существующие паттерны (sheet/dialog/table/form status).

## 6. Анти-паттерны

- Запросы через `fetch/axios` прямо в JSX-компоненте вместо feature API hooks.
- Копипаста таблиц/форм между фичами без выделения shared-компонента.
- Хранение server state в Redux.
- Смешивание авторизации, бизнес-логики и рендера в одном большом компоненте.

## 7. Проверка перед завершением

```bash
cd admin
npm run lint
npm run build
```
