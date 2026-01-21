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
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="glass-input p-4 rounded-3xl h-[88px] animate-pulse" />
        ))}
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      <StatCard
        label="Сообщений сегодня"
        value={stats?.today_messages ?? 0}
        icon={<MessageSquare className="w-5 h-5" />}
        variant="primary"
      />
      <StatCard
        label="Всего сообщений"
        value={stats?.total_messages ?? 0}
        icon={<TrendingUp className="w-5 h-5" />}
        variant="green"
      />
      <StatCard
        label="Документов"
        value={stats?.documents_count ?? 0}
        icon={<FileText className="w-5 h-5" />}
        variant="amber"
      />
      <StatCard
        label="Пользователей"
        value={stats?.users_count ?? 0}
        icon={<Users className="w-5 h-5" />}
        variant="primary"
      />
    </div>
  );
}
