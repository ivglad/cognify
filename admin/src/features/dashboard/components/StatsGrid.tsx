import { useState, useEffect } from 'react';
import { MessageSquare, FileText, Users, TrendingUp } from 'lucide-react';
import { StatCard } from '@/components/shared';
import type { DashboardStats } from '../types';

interface StatsGridProps {
  stats?: DashboardStats;
  isLoading?: boolean;
}

export function StatsGrid({ stats, isLoading }: StatsGridProps) {
  // Delay loading skeleton to avoid flashing
  const [showSkeleton, setShowSkeleton] = useState(false);

  useEffect(() => {
    let timeout: ReturnType<typeof setTimeout>;
    if (isLoading) {
      timeout = setTimeout(() => setShowSkeleton(true), 200);
    } else {
      setShowSkeleton(false);
    }
    return () => clearTimeout(timeout);
  }, [isLoading]);

  if (isLoading) {
    if (!showSkeleton) return null;

    return (
      <div className="grid grid-cols-2 gap-3 md:grid-cols-2 lg:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="glass-input h-[72px] animate-pulse rounded-2xl p-3" />
        ))}
      </div>
    );
  }

  return (
    <div className="grid grid-cols-2 gap-2 sm:gap-4 md:grid-cols-2 lg:grid-cols-4">
      <StatCard
        label="Сообщений сегодня"
        value={stats?.today_messages ?? 0}
        icon={<MessageSquare className="h-4 w-4" />}
        variant="primary"
      />
      <StatCard
        label="Всего сообщений"
        value={stats?.total_messages ?? 0}
        icon={<TrendingUp className="h-4 w-4" />}
        variant="green"
      />
      <StatCard
        label="Документов"
        value={stats?.documents_count ?? 0}
        icon={<FileText className="h-4 w-4" />}
        variant="amber"
      />
      <StatCard
        label="Пользователей"
        value={stats?.users_count ?? 0}
        icon={<Users className="h-4 w-4" />}
        variant="primary"
      />
    </div>
  );
}
