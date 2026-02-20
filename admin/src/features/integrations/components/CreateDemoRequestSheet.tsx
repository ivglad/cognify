import { useState } from 'react';
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Button } from '@/components/ui/button';
import { Switch } from '@/components/ui/switch';
import { Loader2, X, CheckCircle2 } from 'lucide-react';
import type { CreateDemoRequestDto, DemoLimits } from '../types';

interface CreateDemoRequestSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSubmit: (dto: CreateDemoRequestDto) => Promise<void>;
  isSubmitting?: boolean;
  defaultLimits?: DemoLimits;
}

const LIMIT_FIELDS: { key: keyof DemoLimits; label: string }[] = [
  { key: 'max_users', label: 'Пользователей' },
  { key: 'max_documents', label: 'Документов' },
  { key: 'max_storage_mb', label: 'Хранилище (МБ)' },
  { key: 'max_document_size_mb', label: 'Размер файла (МБ)' },
  { key: 'max_requests_per_day', label: 'Запросов / день' },
  { key: 'max_tokens_per_day', label: 'Токенов / день' },
  { key: 'max_stt_seconds_per_day', label: 'Голосовых сек. / день' },
];

const EMPTY_FORM = {
  name: '',
  email: '',
  phone: '',
  company: '',
  source: '',
};

const DEFAULT_LIMITS_STATE: Record<keyof DemoLimits, string> = {
  max_users: '1',
  max_documents: '3',
  max_storage_mb: '100',
  max_document_size_mb: '30',
  max_requests_per_day: '20',
  max_tokens_per_day: '250000',
  max_stt_seconds_per_day: '1800',
};

export function CreateDemoRequestSheet({
  open,
  onOpenChange,
  onSubmit,
  isSubmitting,
  defaultLimits,
}: CreateDemoRequestSheetProps) {
  const [form, setForm] = useState(EMPTY_FORM);
  const [successEmail, setSuccessEmail] = useState<string | null>(null);
  const [customizeLimits, setCustomizeLimits] = useState(false);
  const [limitsState, setLimitsState] = useState<Record<keyof DemoLimits, string>>(
    defaultLimits
      ? (Object.fromEntries(
          Object.entries(defaultLimits).map(([k, v]) => [k, String(v)])
        ) as Record<keyof DemoLimits, string>)
      : DEFAULT_LIMITS_STATE
  );

  const handleChange = (field: keyof typeof EMPTY_FORM) => (
    e: React.ChangeEvent<HTMLInputElement>
  ) => setForm((prev) => ({ ...prev, [field]: e.target.value }));

  const handleLimitChange = (key: keyof DemoLimits) => (
    e: React.ChangeEvent<HTMLInputElement>
  ) => setLimitsState((prev) => ({ ...prev, [key]: e.target.value }));

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const dto: CreateDemoRequestDto = {
      name: form.name.trim(),
      email: form.email.trim(),
      ...(form.phone?.trim() && { phone: form.phone.trim() }),
      ...(form.company?.trim() && { company: form.company.trim() }),
      ...(form.source?.trim() && { source: form.source.trim() }),
    };
    if (customizeLimits) {
      dto.limits = Object.fromEntries(
        LIMIT_FIELDS.map(({ key }) => [key, parseInt(limitsState[key]) || 0])
      ) as Partial<DemoLimits>;
    }
    await onSubmit(dto);
    setSuccessEmail(dto.email);
    setForm(EMPTY_FORM);
    setCustomizeLimits(false);
  };

  const handleClose = () => {
    setSuccessEmail(null);
    setForm(EMPTY_FORM);
    setCustomizeLimits(false);
    onOpenChange(false);
  };

  return (
    <Sheet open={open} onOpenChange={handleClose}>
      <SheetContent className="glass-panel border-white/10 bg-dark-900/95 backdrop-blur-xl w-full sm:max-w-lg overflow-y-auto [&>button]:hidden">
        <SheetHeader>
          <div className="flex items-start justify-between gap-4">
            <SheetTitle className="text-white text-xl">
              Выдать demo-доступ
            </SheetTitle>
            <Button
              variant="ghost"
              size="icon"
              onClick={handleClose}
              className="text-slate-400 hover:text-white shrink-0"
            >
              <X className="w-5 h-5" />
            </Button>
          </div>
        </SheetHeader>

        {successEmail ? (
          <div className="mt-10 flex flex-col items-center gap-4 text-center">
            <CheckCircle2 className="w-12 h-12 text-emerald-400" />
            <div>
              <p className="text-lg font-semibold text-white">Доступ выдан</p>
              <p className="mt-1 text-sm text-slate-400">
                Письмо с паролем отправлено на{' '}
                <span className="font-mono text-slate-200">{successEmail}</span>
              </p>
            </div>
            <div className="flex gap-2 mt-4">
              <Button
                variant="outline"
                className="border-white/10 text-slate-300 hover:bg-white/10"
                onClick={() => setSuccessEmail(null)}
              >
                Выдать ещё
              </Button>
              <Button
                className="bg-primary-500 hover:bg-primary-600 text-white"
                onClick={handleClose}
              >
                Закрыть
              </Button>
            </div>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="mt-8 space-y-5">
            <div className="space-y-2">
              <Label className="text-slate-300">
                Имя <span className="text-red-400">*</span>
              </Label>
              <Input
                required
                value={form.name}
                onChange={handleChange('name')}
                placeholder="Иван Иванов"
                className="glass-input border-white/10 text-white"
              />
            </div>

            <div className="space-y-2">
              <Label className="text-slate-300">
                Email <span className="text-red-400">*</span>
              </Label>
              <Input
                required
                type="email"
                value={form.email}
                onChange={handleChange('email')}
                placeholder="ivan@company.ru"
                className="glass-input border-white/10 text-white"
              />
            </div>

            <div className="space-y-2">
              <Label className="text-slate-300">Телефон</Label>
              <Input
                type="tel"
                value={form.phone}
                onChange={handleChange('phone')}
                placeholder="+7 900 000-00-00"
                className="glass-input border-white/10 text-white"
              />
            </div>

            <div className="space-y-2">
              <Label className="text-slate-300">Компания</Label>
              <Input
                value={form.company}
                onChange={handleChange('company')}
                placeholder="ООО Название"
                className="glass-input border-white/10 text-white"
              />
            </div>

            <div className="space-y-2">
              <Label className="text-slate-300">Источник</Label>
              <Input
                value={form.source}
                onChange={handleChange('source')}
                placeholder="admin_manual"
                className="glass-input border-white/10 text-white"
              />
              <p className="text-xs text-slate-500">
                Метка для отслеживания. По умолчанию — admin_manual
              </p>
            </div>

            {/* Секция кастомных лимитов */}
            <div className="rounded-lg border border-white/5 bg-white/[0.02] p-4 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-slate-200">Индивидуальные лимиты</p>
                  <p className="text-xs text-slate-500 mt-0.5">По умолчанию применяются глобальные настройки</p>
                </div>
                <Switch checked={customizeLimits} onCheckedChange={setCustomizeLimits} />
              </div>
              {customizeLimits && (
                <div className="grid grid-cols-2 gap-3 pt-1">
                  {LIMIT_FIELDS.map(({ key, label }) => (
                    <div key={key} className="space-y-1.5">
                      <Label className="text-xs text-slate-400">{label}</Label>
                      <Input
                        type="number"
                        min={0}
                        value={limitsState[key]}
                        onChange={handleLimitChange(key)}
                        className="glass-input border-white/10 text-white h-8 text-sm"
                      />
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="pt-2 border-t border-white/5">
              <p className="text-xs text-slate-500 mb-4">
                Будет создан demo-тенант и пользователь. Письмо с паролем отправится на указанный email.
                Проверки throttle и cooldown не применяются.
              </p>
              <div className="flex justify-end gap-2">
                <Button
                  type="button"
                  variant="outline"
                  onClick={handleClose}
                  className="border-white/10 text-slate-300 hover:bg-white/10"
                >
                  Отмена
                </Button>
                <Button
                  type="submit"
                  disabled={isSubmitting || !form.name.trim() || !form.email.trim()}
                  className="bg-primary-500 hover:bg-primary-600 text-white"
                >
                  {isSubmitting && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                  Выдать доступ
                </Button>
              </div>
            </div>
          </form>
        )}
      </SheetContent>
    </Sheet>
  );
}
