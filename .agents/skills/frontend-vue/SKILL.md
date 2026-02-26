---
name: frontend-vue
description: Разработка пользовательского UI в `frontend/` (Vue 3 + Vite). Используйте, когда задача затрагивает Vue-компоненты, composables, роутинг, Pinia, Vue Query, PrimeVue, TailwindCSS, motion-v, PWA и интеграцию с backend API.
---

# Frontend Development (Vue 3)

## 1. Базовый стек и опорные точки

- Node `>=22`, Vue `3` (`<script setup>`), Vite `7`, TailwindCSS `4`, PrimeVue `4`.
- Server state: `@tanstack/vue-query`.
- Анимации: `motion-v` + проектные presets.
- Авто-импорты и авто-регистрация компонентов уже настроены в `frontend/vite.config.js`.

Ключевые файлы:

- `frontend/src/helpers/api/api.js`, `frontend/src/helpers/api/queries.js`
- `frontend/src/router/index.js`
- `frontend/src/plugins/primevue/components.js`, `frontend/src/plugins/primevue/preset.js`
- `frontend/src/composables/animations/useAnimationPresets.js`, `frontend/src/composables/animations/useChatAnimations.js`
- `frontend/src/composables/demo/useDemoAccess.js`
- `frontend/src/components/ui/animations/AnimatedContainer.vue`, `frontend/src/components/ui/animations/AnimatedList.vue`
- `frontend/src/App.vue`, `frontend/src/components/chat/ChatContainer.vue`

## 2. Reuse-First workflow

1. Найди аналогичный экран/компонент в `frontend/src/views`, `frontend/src/components`, `frontend/src/composables`.
2. Переиспользуй существующий composable/helper/store.
3. Если нужен новый API-вызов, добавь его в `helpers/api` и используй через Vue Query/composable, а не прямым `axios` в компоненте.
4. Сохрани текущие контракты ответа backend и обработку ошибок.

## 3. Правила композиции

- Держи страницу (`views/*`) как оркестратор сценария.
- Выноси бизнес-логику и сайд-эффекты в `composables/*` или `stores/*`.
- Разделяй крупные UI-блоки на небольшие компоненты с чёткими props/events.
- Состояния `loading`, `empty`, `error`, `success` обрабатывай явно.
- Не создавай дублирующие composables с почти одинаковой логикой.
- Для demo-доступа используй `useDemoAccess` (единый источник `access-state`, лимитов и статуса блокировки/истечения).

## 4. Консистентность UI и анимаций

- Используй PrimeVue и существующие проектные UI-компоненты в первую очередь.
- Соблюдай существующую систему стилей (`assets/styles/*`, Tailwind utility-подход).
- Для анимаций используй `useChatAnimations` и presets из `useAnimationPresets.js`.
- Не дублируй inline-параметры анимации по нескольким компонентам, если можно добавить/переиспользовать preset.
- Иконки подключай через существующую `custom`-коллекцию (`src/assets/svg/icons`).

## 5. Роутинг и авторизация

- Изменяй guard-логику только после проверки сценариев `/auth`, `/chat`, deep-link и fallback.
- Не ломай текущие переходы и очистку auth-state при `401`.
- При изменениях demo-flow проверяй связку `apiGetAccessState` → `useDemoAccess` → уведомления/блокировки в `App.vue` и `ChatContainer.vue`.

## 6. Анти-паттерны

- Прямые API-вызовы в шаблоне или UI-компоненте без composable/query-слоя.
- Локальные стили/цвета «вручную», если есть проектный токен/утилита.
- Повторяющиеся фрагменты анимаций в нескольких файлах.
- Большие «всё-в-одном» компоненты со смешанной логикой UI, API и состояния.
- Дублирование логики demo-лимитов в отдельных компонентах вместо централизации в `useDemoAccess`.

## 7. Проверка перед завершением

```bash
cd frontend
npm run build
```

Если менялся роутинг, auth-flow или анимации, дополнительно проверь сценарий в dev-режиме:

```bash
npm run dev
```
