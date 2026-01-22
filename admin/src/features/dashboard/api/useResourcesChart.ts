import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type { ChartData, ChartPeriod } from '../types';
import { getMockResourcesChart } from '../mocks';

// Флаг для использования mock данных (true = mock, false = API)
const USE_MOCK = false;

interface UseResourcesChartParams {
  period?: ChartPeriod;
  tenantId?: number | null;
}

export function useResourcesChart({ period = '7', tenantId }: UseResourcesChartParams = {}) {
  return useQuery({
    queryKey: ['dashboard', 'charts', 'resources', period, tenantId],
    queryFn: async () => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 700));
        return getMockResourcesChart(period);
      }

      const { data } = await api.get<{ success: boolean; data: ChartData }>(
        '/admin/dashboard/charts/resources',
        { params: { period, tenant_id: tenantId } }
      );
      return data.data;
    },
  });
}
