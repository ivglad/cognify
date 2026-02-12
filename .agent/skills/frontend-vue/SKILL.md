---
name: frontend-vue
description: Разработка пользовательского UI в `frontend/` (Vue 3 + Vite). Используйте, когда задача относится к Vue-компонентам, роутингу, Pinia, PrimeVue, TailwindCSS, auto-import, PWA, и интеграции с backend API.
---

# Frontend Development (Vue 3)

## 1. Стек

- Vue `3.5+` (`<script setup>`)
- Vite `7.x`
- TailwindCSS `4.x` + `@tailwindcss/vite`
- PrimeVue `4.x` + `@primevue/auto-import-resolver`
- Pinia `3.x`
- Vue Router `4.x`
- `@tanstack/vue-query`
- `motion-v`
- `unplugin-auto-import`, `unplugin-vue-components`, `unplugin-icons`

## 2. Важные особенности конфигурации

`frontend/vite.config.js` уже настраивает auto-import и auto-components.

**Не импортируйте вручную без необходимости**:

- Vue API: `ref`, `computed`, `watch`, ...
- Router API: `useRouter`, `useRoute`
- Pinia/Vue Query/PrimeVue helpers
- Компоненты из `src/components` и PrimeVue

Также настроены:

- иконки из `src/assets/svg/icons` (`custom` collection);
- PWA включается через `VITE_ENABLE_PWA=true`;
- polling watcher для Docker через `CHOKIDAR_*`.

## 3. Структура `src/`

- `views/` — роут-страницы.
- `components/` — переиспользуемые UI-компоненты.
- `layouts/` — layout-компоненты.
- `composables/` — бизнесовые composition hooks.
- `stores/` — Pinia store.
- `helpers/`, `utils/` — утилиты.
- `plugins/` — инициализация плагинов (PrimeVue и др.).

## 4. Правила разработки

- Компоненты: `PascalCase.vue`, Composition API.
- Логику страницы держите в composables/store, а не в шаблоне.
- Не дублируйте API-вызовы в разных компонентах: выносите в helper/composable.
- Предпочитайте Tailwind-утилиты вместо разрастания `scoped` CSS.
- Сохраняйте единый стиль UX-состояний: loading/empty/error/success.

## 5. Роутинг и авторизация

- Роуты и middleware находятся в `src/router/index.js`.
- Не ломайте текущую логику guard’ов (`/auth` ↔ `/chat`) без анализа сценариев входа.
- При изменении роутинга проверяйте deep-link и fallback-сценарии.

## 6. Производительность

- Используйте lazy import страниц (`() => import(...)`).
- Учитывайте размер пакета при добавлении новых библиотек.
- Избегайте тяжелых вычислений в реактивных цепочках без мемоизации.

## 7. Проверка перед завершением

```bash
cd frontend
npm run build
```

При необходимости дополнительно проверьте dev-режим:

```bash
npm run dev
```
