---
name: frontend-vue
description: Разработка Frontend части на Vue 3. Стек: Vite, TailwindCSS 4, PrimeVue 4, Pinia. Правила авто-импортов и структуры компонентов. Используйте, когда задача относится к `frontend/`, компонентам Vue, Pinia store, Vue Router, TailwindCSS, PrimeVue или VueUse.
---

# Frontend Development (Vue 3)

## Стек технологий

- **UI Framework**: Vue 3.5+ (Composition API, `<script setup>`)
- **Build Tool**: Vite 7.x
- **Styling**: TailwindCSS 4.x (+ `@tailwindcss/vite` плагин)
- **Components Lib**: PrimeVue 4.x (Unstyled или с пресетами, через `tailwindcss-primeui`)
- **State Management**: Pinia 3.x
- **Icons**: `unplugin-icons` (иконки как компоненты `~icons/...` или `<i-custom-...>`)
- **Router**: Vue Router 4.x

## Авто-импорты (Auto Imports)

В проекте настроены `unplugin-auto-import` и `unplugin-vue-components`.

**ВАЖНО**: Вам НЕ нужно вручную импортировать многие вещи.

- **Vue**: `ref`, `computed`, `watch`, `onMounted` и др. — доступны глобально.
- **Vue Router**: `useRouter`, `useRoute`.
- **Pinia**: `storeToRefs`, `defineStore`.
- **VueUse**: `onClickOutside`, `useScroll`, `useDebounceFn`.
- **Libs**: `axios` (как `axios`), `zod` (как `z`).
- **Компоненты**: Все компоненты из `src/components` авто-импортируются. Просто используйте их в шаблоне: `<MyComponent />`.
- **PrimeVue**: Компоненты PrimeVue (Button, InputText и т.д.) также авто-импортируются.

## Правила разработки

### 1. Компоненты (`.vue`)

- Используйте `<script setup>`.
- Имя файла: `PascalCase.vue` (напр., `UserProfile.vue`).
- Имя компонента (в коде): совпадающее с именем файла.

### 2. Стилизация (TailwindCSS 4)

- Используйте утилитарные классы Tailwind.
- Версия 4 использует CSS-first конфигурацию (через `@theme` в CSS), но основные утилиты те же.
- **PrimeVue**: Используется `tailwindcss-primeui` и пресеты. Стилизация компонентов PrimeVue часто делается через `pt` (Pass Through) или глобальные стили темы, но предпочтительнее использовать встроенные возможности темизации PrimeVue 4.
- Избегайте написания кастомного CSS в `<style scoped>`, если задачу можно решить через Tailwind.

### 3. Иконки

Используется `unplugin-icons`.

- Кастомные иконки лежат в `src/assets/svg/icons`.
- Использование: `<icon-custom-name />` (благодаря `IconsResolver` c префиксом `icon` или без, проверьте `components.d.ts` если сомневаетесь, но обычно работает `<IEpPlus />` для ElementPlus или `<ICustomMyIcon />`).
- В конфиге Vite настроен `custom` collection.

### 4. Структура папок (`src/`)

- `assets/` — статика (картинки, стили).
- `components/` — Vue компоненты (Shared).
- `composables/` — Хуки Composition API (Auto-imported).
- `helpers/`, `utils/` — Вспомогательные функции (Auto-imported).
- `stores/` — Pinia сторы (Auto-imported).
- `views/` (или `pages/`) — Страницы маршрутизатора.
- `layouts/` — Общие макеты страниц.

### 5. PWA

Включена поддержка PWA (`vite-plugin-pwa`). При изменении ассетов может потребоваться перегенерация (`pwa-assets-generator`).
