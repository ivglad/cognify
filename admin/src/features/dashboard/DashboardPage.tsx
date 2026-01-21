import { useState } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { selectIsSuperAdmin, selectSelectedTenantId, setSelectedTenant } from '@/features/auth/authSlice';
import { useDashboardStats, useMessagesChart, useResourcesChart } from './api';
import { StatsGrid, MessagesChart, ResourcesChart, TenantSelector } from './components';
import type { ChartPeriod } from './types';

export function DashboardPage() {
  const dispatch = useDispatch();
  const isSuperAdmin = useSelector(selectIsSuperAdmin);
  const selectedTenantId = useSelector(selectSelectedTenantId);

  const [messagesPeriod, setMessagesPeriod] = useState<ChartPeriod>('7');
  const [resourcesPeriod, setResourcesPeriod] = useState<ChartPeriod>('7');

  // API queries
  const { data: stats, isLoading: statsLoading } = useDashboardStats({ tenantId: selectedTenantId });
  const { data: messagesData, isLoading: messagesLoading } = useMessagesChart({
    period: messagesPeriod,
    tenantId: selectedTenantId,
  });
  const { data: resourcesData, isLoading: resourcesLoading } = useResourcesChart({
    period: resourcesPeriod,
    tenantId: selectedTenantId,
  });

  const handleTenantChange = (tenantId: number | null) => {
    dispatch(setSelectedTenant(tenantId));
  };

  return (
    <div className="p-8 space-y-8">
      {/* Заголовок страницы */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-4xl font-bold text-white tracking-tight">Дашборд</h1>
          <p className="text-slate-400 mt-1">Обзор активности и статистика системы</p>
        </div>

        {/* Селектор организации (только для Super Admin) */}
        {isSuperAdmin && (
          <TenantSelector value={selectedTenantId} onChange={handleTenantChange} />
        )}
      </div>

      {/* Статистика */}
      <StatsGrid stats={stats} isLoading={statsLoading} />

      {/* Графики */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <MessagesChart
          data={messagesData}
          isLoading={messagesLoading}
          period={messagesPeriod}
          onPeriodChange={setMessagesPeriod}
        />
        <ResourcesChart
          data={resourcesData}
          isLoading={resourcesLoading}
          period={resourcesPeriod}
          onPeriodChange={setResourcesPeriod}
        />
      </div>
    </div>
  );
}
