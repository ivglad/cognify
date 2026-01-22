# 01. Dashboard Implementation Plan

## Обзор
Главная страница с статистикой и графиками.

---

## Компоненты

### Структура страницы
```
DashboardPage
├── PageHeader (title + tenant selector)
├── StatsGrid (4 карточки)
│   ├── StatCard: Сообщений сегодня
│   ├── StatCard: Всего сообщений
│   ├── StatCard: Документов
│   └── StatCard: Пользователей
├── ChartsGrid (2 графика)
│   ├── MessagesChart (Area Chart - Interactive)
│   └── ResourcesChart (Area Chart - Interactive)
```

### Файлы
| Файл | Описание |
|------|----------|
| `features/dashboard/DashboardPage.tsx` | Страница |
| `features/dashboard/api/useDashboardStats.ts` | Hook для статистики |
| `features/dashboard/api/useMessagesChart.ts` | Hook для графика сообщений |
| `features/dashboard/api/useResourcesChart.ts` | Hook для графика ресурсов |
| `features/dashboard/components/StatsGrid.tsx` | Сетка статистики |
| `features/dashboard/components/MessagesChart.tsx` | График сообщений |
| `features/dashboard/components/ResourcesChart.tsx` | График AI ресурсов |

---

## API Integration

### Endpoints
```tsx
// GET /api/admin/dashboard/stats?tenant_id=
interface DashboardStats {
  messages_today: number;
  messages_total: number;
  documents_count: number;
  users_count: number;
}

// GET /api/admin/dashboard/charts/messages?period=7&tenant_id=
interface MessagesChartData {
  labels: string[];
  datasets: { label: string; data: number[] }[];
}

// GET /api/admin/dashboard/charts/resources?period=7&tenant_id=
interface ResourcesChartData {
  labels: string[];
  datasets: { label: string; data: number[] }[];
}
```

### Hooks
```tsx
export function useDashboardStats(tenantId?: number) {
  return useQuery({
    queryKey: ['dashboard', 'stats', tenantId],
    queryFn: () => api.get('/admin/dashboard/stats', { params: { tenant_id: tenantId } }),
  });
}
```

---

## UI Components

### StatCard (из mockup)
```tsx
<div className="glass-input p-4 rounded-3xl flex items-center justify-between">
  <div>
    <div className="text-slate-400 text-xs font-bold uppercase">{label}</div>
    <div className="text-2xl font-bold text-white mt-1">{value}</div>
  </div>
  <div className="w-10 h-10 bg-primary-500/20 rounded-full flex items-center justify-center text-primary-400">
    {icon}
  </div>
</div>
```

### Charts (shadcn Area Chart - Interactive)
```tsx
import { Area, AreaChart, CartesianGrid, XAxis } from "recharts"
import { ChartContainer, ChartTooltip, ChartTooltipContent } from "@/components/ui/chart"

// С переключателем периода: 7 / 14 / 30 дней
```

---

## Tenant Selector (для Super Admin)
```tsx
// Если user.is_super_admin → показать Select с организациями
// selectedTenantId хранится в Redux
<Select value={selectedTenantId} onValueChange={setTenant}>
  <SelectItem value={null}>Все организации</SelectItem>
  {tenants.map(t => <SelectItem key={t.id} value={t.id}>{t.name}</SelectItem>)}
</Select>
```
