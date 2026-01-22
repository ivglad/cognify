import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type { DashboardStats } from '../types';
import { mockDashboardStats } from '../mocks';

// Флаг для использования mock данных (true = mock, false = API)
const USE_MOCK = false;

interface UseDashboardStatsParams {
  tenantId?: number | null;
}

export function useDashboardStats({ tenantId }: UseDashboardStatsParams = {}) {
  return useQuery({
    queryKey: ['dashboard', 'stats', tenantId],
    queryFn: async () => {
      if (USE_MOCK) {
        // Имитация задержки сети
        await new Promise((resolve) => setTimeout(resolve, 500));
        return mockDashboardStats;
      }

      const { data } = await api.get<{ success: boolean; data: DashboardStats }>(
        '/admin/dashboard/stats',
        { params: { tenant_id: tenantId } }
      );
      return data.data;
    },
  });
}
