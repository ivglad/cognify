import { MessageSquare, FileText, Users, TrendingUp } from 'lucide-react';
import { StatCard } from '@/components/shared';
import type { DashboardStats } from '../types';

interface StatsGridProps {
  stats?: DashboardStats;
  isLoading?: boolean;
}

export function StatsGrid({ stats, isLoading }: StatsGridProps) {
  if (isLoading) {
    return (
      <div className="grid grid-cols-2 md:grid-cols-2 lg:grid-cols-4 gap-3">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="glass-input p-3 rounded-2xl h-[72px] animate-pulse" />
        ))}
      </div>
    );
  }

  return (
    <div className="grid grid-cols-2 md:grid-cols-2 lg:grid-cols-4 gap-2 sm:gap-4">
      <StatCard
        label="Сообщений сегодня"
        value={stats?.today_messages ?? 0}
        icon={<MessageSquare className="w-4 h-4" />}
        variant="primary"
      />
      <StatCard
        label="Всего сообщений"
        value={stats?.total_messages ?? 0}
        icon={<TrendingUp className="w-4 h-4" />}
        variant="green"
      />
      <StatCard
        label="Документов"
        value={stats?.documents_count ?? 0}
        icon={<FileText className="w-4 h-4" />}
        variant="amber"
      />
      <StatCard
        label="Пользователей"
        value={stats?.users_count ?? 0}
        icon={<Users className="w-4 h-4" />}
        variant="primary"
      />
    </div>
  );
}
