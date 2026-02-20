import { useState, useEffect } from 'react';
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { Button } from '@/components/ui/button';
import { Loader2, X } from 'lucide-react';
import type { Organization, CreateOrganizationDto, AccessType, AccessStatus } from '../types';

interface OrganizationFormSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  organization?: Organization | null;
  onSubmit: (data: CreateOrganizationDto) => void;
  isSubmitting?: boolean;
}

const selectClass = 'w-full glass-input border border-white/10 text-white bg-transparent rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-primary-500/50';

export function OrganizationFormSheet({
  open,
  onOpenChange,
  organization,
  onSubmit,
  isSubmitting,
}: OrganizationFormSheetProps) {
  const [name, setName] = useState('');
  const [slug, setSlug] = useState('');
  const [isActive, setIsActive] = useState(true);
  const [accessType, setAccessType] = useState<AccessType>('regular');
  const [accessStatus, setAccessStatus] = useState<AccessStatus>('active');
  const [accessExpiresAt, setAccessExpiresAt] = useState('');

  const isEditing = !!organization;
  const isDemo = accessType === 'demo';

  // Заполнение формы при редактировании
  useEffect(() => {
    if (organization) {
      setName(organization.name);
      setSlug(organization.slug);
      setIsActive(organization.is_active);
      setAccessType(organization.access_type ?? 'regular');
      setAccessStatus(organization.access_status ?? 'active');
      setAccessExpiresAt(
        organization.access_expires_at
          ? organization.access_expires_at.slice(0, 16)
          : ''
      );
    } else {
      setName('');
      setSlug('');
      setIsActive(true);
      setAccessType('regular');
      setAccessStatus('active');
      setAccessExpiresAt('');
    }
  }, [organization, open]);

  // При смене типа на demo — ставим дефолтную дату (+3 дня)
  const handleAccessTypeChange = (value: AccessType) => {
    setAccessType(value);
    if (value === 'demo' && !accessExpiresAt) {
      const defaultExpiry = new Date();
      defaultExpiry.setDate(defaultExpiry.getDate() + 3);
      setAccessExpiresAt(defaultExpiry.toISOString().slice(0, 16));
    }
  };

  // Автогенерация slug из названия
  const handleNameChange = (value: string) => {
    setName(value);
    if (!isEditing) {
      const generatedSlug = value
        .toLowerCase()
        .replace(/[^a-zа-яё0-9\s-]/gi, '')
        .replace(/\s+/g, '-')
        .replace(/-+/g, '-')
        .replace(/^-|-$/g, '');
      setSlug(generatedSlug);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const payload: CreateOrganizationDto = {
      name,
      slug,
      is_active: isActive,
      access_type: accessType,
    };

    if (isDemo) {
      payload.access_status = accessStatus;
      payload.access_expires_at = accessExpiresAt ? new Date(accessExpiresAt).toISOString() : null;
    }

    onSubmit(payload);
  };

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="glass-panel border-white/10 bg-dark-900/95 backdrop-blur-xl w-full sm:max-w-lg overflow-y-auto [&>button]:hidden">
        <SheetHeader>
          <div className="flex items-start justify-between gap-4">
            <SheetTitle className="text-white text-xl">
              {isEditing ? 'Редактировать организацию' : 'Новая организация'}
            </SheetTitle>
            <Button
              variant="ghost"
              size="icon"
              onClick={() => onOpenChange(false)}
              className="text-slate-400 hover:text-white hover:bg-white/10 flex-shrink-0"
            >
              <X className="w-5 h-5" />
            </Button>
          </div>
        </SheetHeader>

        <form onSubmit={handleSubmit} className="mt-8 space-y-6">
          {/* Название */}
          <div className="space-y-2">
            <Label htmlFor="name" className="text-slate-300">
              Название
            </Label>
            <Input
              id="name"
              value={name}
              onChange={(e) => handleNameChange(e.target.value)}
              placeholder="Acme Corporation"
              required
              className="glass-input border-white/10 text-white placeholder:text-slate-500"
            />
          </div>

          {/* Slug */}
          <div className="space-y-2">
            <Label htmlFor="slug" className="text-slate-300">
              Slug
            </Label>
            <Input
              id="slug"
              value={slug}
              onChange={(e) => setSlug(e.target.value)}
              placeholder="acme-corp"
              required
              className="glass-input border-white/10 text-white placeholder:text-slate-500 font-mono"
            />
            <p className="text-xs text-slate-500">
              Уникальный идентификатор для URL
            </p>
          </div>

          {/* Активна */}
          <div className="flex items-center justify-between py-2">
            <div>
              <Label htmlFor="is_active" className="text-slate-300">
                Активна
              </Label>
              <p className="text-xs text-slate-500 mt-1">
                Неактивные организации не могут использовать систему
              </p>
            </div>
            <Switch
              id="is_active"
              checked={isActive}
              onCheckedChange={setIsActive}
            />
          </div>

          {/* Тип доступа */}
          <div className="space-y-2">
            <Label className="text-slate-300">Тип доступа</Label>
            <select
              value={accessType}
              onChange={(e) => handleAccessTypeChange(e.target.value as AccessType)}
              className={selectClass}
            >
              <option value="regular">Regular — постоянный</option>
              <option value="demo">Demo — пробный</option>
            </select>
          </div>

          {/* Demo-поля */}
          {isDemo && (
            <div className="space-y-4 p-4 rounded-xl border border-amber-500/20 bg-amber-500/5">
              <p className="text-xs text-amber-400 font-medium uppercase tracking-wide">
                Настройки Demo-доступа
              </p>

              {/* Статус */}
              <div className="space-y-2">
                <Label className="text-slate-300">Статус</Label>
                <select
                  value={accessStatus}
                  onChange={(e) => setAccessStatus(e.target.value as AccessStatus)}
                  className={selectClass}
                >
                  <option value="active">Активен</option>
                  <option value="expired">Истёк</option>
                  <option value="blocked">Заблокирован</option>
                </select>
              </div>

              {/* Дата истечения */}
              <div className="space-y-2">
                <Label htmlFor="access_expires_at" className="text-slate-300">
                  Действует до
                </Label>
                <Input
                  id="access_expires_at"
                  type="datetime-local"
                  value={accessExpiresAt}
                  onChange={(e) => setAccessExpiresAt(e.target.value)}
                  className="glass-input border-white/10 text-white [color-scheme:dark]"
                />
              </div>
            </div>
          )}

          {/* Кнопки */}
          <div className="flex gap-3 pt-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
              className="flex-1 border-white/10 text-slate-300 hover:bg-white/10"
            >
              Отмена
            </Button>
            <Button
              type="submit"
              disabled={isSubmitting || !name || !slug}
              className="flex-1 bg-primary-500 hover:bg-primary-600 text-white"
            >
              {isSubmitting && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
              {isEditing ? 'Сохранить' : 'Создать'}
            </Button>
          </div>
        </form>
      </SheetContent>
    </Sheet>
  );
}
