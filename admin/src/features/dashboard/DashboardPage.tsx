import { useState } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { selectIsSuperAdmin, selectSelectedTenantId, setSelectedTenant } from '@/features/auth/authSlice';
import { useDashboardStats, useMessagesChart, useResourcesChart } from './api';
import { DemoAccessCard, StatsGrid, MessagesChart, ResourcesChart, TenantSelector } from './components';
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
    <div className="p-4 lg:p-8 space-y-4 lg:space-y-8">
      {/* Заголовок страницы */}
      <div className="flex flex-col gap-3 lg:gap-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="min-w-0">
            <h1 className="text-2xl lg:text-4xl font-bold text-white tracking-tight">Дашборд</h1>
            <p className="text-slate-400 text-sm lg:text-base mt-1">Обзор активности и статистика системы</p>
          </div>

          {/* Селектор организации (только для Super Admin) */}
          {isSuperAdmin && (
            <div className="shrink-0 w-full sm:w-auto">
              <TenantSelector value={selectedTenantId} onChange={handleTenantChange} />
            </div>
          )}
        </div>
      </div>

      {/* Статистика */}
      <StatsGrid stats={stats} isLoading={statsLoading} />

      {/* Лимиты demo-доступа */}
      {stats?.demo_access && <DemoAccessCard demoAccess={stats.demo_access} />}

      {/* Графики */}
      <div className="grid grid-cols-1 gap-6">
        <ResourcesChart
          data={resourcesData}
          isLoading={resourcesLoading}
          period={resourcesPeriod}
          onPeriodChange={setResourcesPeriod}
        />
        <MessagesChart
          data={messagesData}
          isLoading={messagesLoading}
          period={messagesPeriod}
          onPeriodChange={setMessagesPeriod}
        />
      </div>
    </div>
  );
}
