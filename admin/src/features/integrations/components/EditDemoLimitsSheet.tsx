import { useState, useEffect } from 'react';
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Button } from '@/components/ui/button';
import { Loader2, X } from 'lucide-react';
import type { DemoRequestItem, DemoLimits } from '../types';

const LIMIT_FIELDS: { key: keyof DemoLimits; label: string }[] = [
  { key: 'max_users', label: 'Пользователей' },
  { key: 'max_documents', label: 'Документов' },
  { key: 'max_storage_mb', label: 'Хранилище (МБ)' },
  { key: 'max_document_size_mb', label: 'Размер файла (МБ)' },
  { key: 'max_requests_per_day', label: 'Запросов / день' },
  { key: 'max_tokens_per_day', label: 'Токенов / день' },
  { key: 'max_stt_seconds_per_day', label: 'Голосовых сек. / день' },
];

interface EditDemoLimitsSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  request: DemoRequestItem | null;
  onSubmit: (id: number, limits: Record<string, number>) => Promise<void>;
  isSubmitting?: boolean;
}

type LimitsState = Record<keyof DemoLimits, string>;

const DEFAULT_STATE: LimitsState = {
  max_users: '1',
  max_documents: '3',
  max_storage_mb: '100',
  max_document_size_mb: '30',
  max_requests_per_day: '20',
  max_tokens_per_day: '250000',
  max_stt_seconds_per_day: '1800',
};

export function EditDemoLimitsSheet({
  open,
  onOpenChange,
  request,
  onSubmit,
  isSubmitting,
}: EditDemoLimitsSheetProps) {
  const [limits, setLimits] = useState<LimitsState>(DEFAULT_STATE);

  useEffect(() => {
    if (!request?.tenant?.limits_json) return;
    const l = request.tenant.limits_json;
    setLimits({
      max_users: String(l.max_users ?? 1),
      max_documents: String(l.max_documents ?? 3),
      max_storage_mb: String(l.max_storage_mb ?? 100),
      max_document_size_mb: String(l.max_document_size_mb ?? 30),
      max_requests_per_day: String(l.max_requests_per_day ?? 20),
      max_tokens_per_day: String(l.max_tokens_per_day ?? 250000),
      max_stt_seconds_per_day: String(l.max_stt_seconds_per_day ?? 1800),
    });
  }, [request]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!request) return;

    const parsed: Record<string, number> = {};
    for (const { key } of LIMIT_FIELDS) {
      parsed[key] = parseInt(limits[key]) || 0;
    }

    await onSubmit(request.id, parsed);
    onOpenChange(false);
  };

  const tenantName = request?.tenant?.name ?? request?.name ?? '—';

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="glass-panel border-white/10 bg-dark-900/95 backdrop-blur-xl w-full sm:max-w-lg overflow-y-auto [&>button]:hidden">
        <SheetHeader>
          <div className="flex items-start justify-between gap-4">
            <div>
              <SheetTitle className="text-white text-xl">Лимиты доступа</SheetTitle>
              <p className="mt-1 text-sm text-slate-400 font-normal">{tenantName}</p>
            </div>
            <Button
              variant="ghost"
              size="icon"
              onClick={() => onOpenChange(false)}
              className="text-slate-400 hover:text-white shrink-0"
            >
              <X className="w-5 h-5" />
            </Button>
          </div>
        </SheetHeader>

        <form onSubmit={handleSubmit} className="mt-8 space-y-4">
          <div className="grid grid-cols-2 gap-4">
            {LIMIT_FIELDS.map(({ key, label }) => (
              <div key={key} className="space-y-2">
                <Label className="text-sm text-slate-300">{label}</Label>
                <Input
                  type="number"
                  min={0}
                  value={limits[key]}
                  onChange={(e) => setLimits((prev) => ({ ...prev, [key]: e.target.value }))}
                  className="glass-input border-white/10 text-white"
                />
              </div>
            ))}
          </div>

          <div className="pt-4 border-t border-white/5">
            <p className="text-xs text-slate-500 mb-4">
              Изменения применяются немедленно. Уже выполняемые запросы не прерываются.
            </p>
            <div className="flex justify-end gap-2">
              <Button
                type="button"
                variant="outline"
                onClick={() => onOpenChange(false)}
                className="border-white/10 text-slate-300 hover:bg-white/10"
              >
                Отмена
              </Button>
              <Button
                type="submit"
                disabled={isSubmitting}
                className="bg-primary-500 hover:bg-primary-600 text-white"
              >
                {isSubmitting && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Сохранить
              </Button>
            </div>
          </div>
        </form>
      </SheetContent>
    </Sheet>
  );
}
