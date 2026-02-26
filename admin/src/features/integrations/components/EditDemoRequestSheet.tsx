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
import { DatePicker } from '@/components/ui/date-picker';
import { Loader2, X } from 'lucide-react';
import type { DemoRequestItem, UpdateDemoRequestDto } from '../types';

interface EditDemoRequestSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  request: DemoRequestItem | null;
  onSubmit: (id: number, dto: UpdateDemoRequestDto) => Promise<void>;
  isSubmitting?: boolean;
}

export function EditDemoRequestSheet({
  open,
  onOpenChange,
  request,
  onSubmit,
  isSubmitting,
}: EditDemoRequestSheetProps) {
  const [name, setName] = useState('');
  const [company, setCompany] = useState('');
  const [phone, setPhone] = useState('');
  const [source, setSource] = useState('');
  const [expiresAt, setExpiresAt] = useState<Date | null>(null);

  useEffect(() => {
    if (!request) return;
    setName(request.name ?? '');
    setCompany(request.company ?? '');
    setPhone(request.phone_normalized ?? '');
    setSource(request.source ?? '');

    const raw = request.tenant?.access_expires_at;
    setExpiresAt(raw ? new Date(raw) : null);
  }, [request]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!request) return;

    const dto: UpdateDemoRequestDto = { name, company, phone, source };
    if (expiresAt) dto.expires_at = expiresAt.toISOString().slice(0, 10);

    await onSubmit(request.id, dto);
    onOpenChange(false);
  };

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="glass-panel border-white/10 bg-dark-900/95 backdrop-blur-xl w-full sm:max-w-lg overflow-y-auto [&>button]:hidden">
        <SheetHeader>
          <div className="flex items-start justify-between gap-4">
            <div>
              <SheetTitle className="text-white text-xl">Редактировать доступ</SheetTitle>
              <p className="mt-1 text-sm text-slate-400 font-normal">
                {request?.email_normalized}
              </p>
            </div>
            <Button
              variant="ghost"
              size="icon"
              onClick={() => onOpenChange(false)}
              className="text-slate-400 hover:text-white shrink-0"
            >
              <X className="h-4 w-4" />
            </Button>
          </div>
        </SheetHeader>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div className="space-y-2">
            <Label className="text-slate-300">Имя</Label>
            <Input
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="glass-input border-white/10 text-white"
            />
          </div>
          <div className="space-y-2">
            <Label className="text-slate-300">Компания</Label>
            <Input
              value={company}
              onChange={(e) => setCompany(e.target.value)}
              className="glass-input border-white/10 text-white"
            />
          </div>
          <div className="space-y-2">
            <Label className="text-slate-300">Телефон</Label>
            <Input
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              className="glass-input border-white/10 text-white"
            />
          </div>
          <div className="space-y-2">
            <Label className="text-slate-300">Источник</Label>
            <Input
              value={source}
              onChange={(e) => setSource(e.target.value)}
              className="glass-input border-white/10 text-white"
            />
          </div>
          <div className="space-y-2">
            <Label className="text-slate-300">Доступ до</Label>
            <DatePicker
              value={expiresAt}
              onChange={(date) => setExpiresAt(date ?? null)}
            />
            <p className="text-xs text-slate-500">Изменит срок доступа тенанта</p>
          </div>

          <div className="flex gap-3 pt-2">
            <Button
              type="submit"
              disabled={isSubmitting}
              className="flex-1 bg-primary-500 hover:bg-primary-600 text-white"
            >
              {isSubmitting && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              Сохранить
            </Button>
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
              className="border-white/10 text-slate-300 hover:bg-white/10"
            >
              Отмена
            </Button>
          </div>
        </form>
      </SheetContent>
    </Sheet>
  );
}
