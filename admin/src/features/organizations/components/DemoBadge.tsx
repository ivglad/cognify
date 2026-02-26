import { Clock, ShieldOff, FlaskConical } from 'lucide-react';
import type { AccessStatus, AccessType } from '../types';

interface DemoBadgeProps {
  accessType: AccessType;
  accessStatus: AccessStatus;
  accessExpiresAt: string | null;
}

const STATUS_CONFIG: Record<AccessStatus, { label: string; className: string }> = {
  active:  { label: 'Активен',  className: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30' },
  expired: { label: 'Истёк',    className: 'bg-red-500/15 text-red-400 border-red-500/30' },
  blocked: { label: 'Заблокирован', className: 'bg-amber-500/15 text-amber-400 border-amber-500/30' },
};

function formatExpiry(iso: string | null): string | null {
  if (!iso) return null;
  return new Date(iso).toLocaleDateString('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    year: '2-digit',
  });
}

export function DemoBadge({ accessType, accessStatus, accessExpiresAt }: DemoBadgeProps) {
  if (accessType !== 'demo') return null;

  const config = STATUS_CONFIG[accessStatus] ?? STATUS_CONFIG.active;
  const expiry = formatExpiry(accessExpiresAt);

  const Icon = accessStatus === 'expired'
    ? Clock
    : accessStatus === 'blocked'
      ? ShieldOff
      : FlaskConical;

  return (
    <div className="flex items-center gap-1.5 flex-wrap">
      <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium border ${config.className}`}>
        <Icon className="w-3 h-3" />
        Demo · {config.label}
      </span>
      {expiry && (
        <span className="text-xs text-slate-500">до {expiry}</span>
      )}
    </div>
  );
}
