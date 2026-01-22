import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type { ChartData, ChartPeriod } from '../types';
import { getMockMessagesChart } from '../mocks';

// Флаг для использования mock данных (true = mock, false = API)
const USE_MOCK = false;

interface UseMessagesChartParams {
  period?: ChartPeriod;
  tenantId?: number | null;
}

export function useMessagesChart({ period = '7', tenantId }: UseMessagesChartParams = {}) {
  return useQuery({
    queryKey: ['dashboard', 'charts', 'messages', period, tenantId],
    queryFn: async () => {
      if (USE_MOCK) {
        await new Promise((resolve) => setTimeout(resolve, 600));
        return getMockMessagesChart(period);
      }

      const { data } = await api.get<{ success: boolean; data: ChartData }>(
        '/admin/dashboard/charts/messages',
        { params: { period, tenant_id: tenantId } }
      );
      return data.data;
    },
  });
}
