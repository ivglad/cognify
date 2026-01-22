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
import type { Organization, CreateOrganizationDto } from '../types';

interface OrganizationFormSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  organization?: Organization | null;
  onSubmit: (data: CreateOrganizationDto) => void;
  isSubmitting?: boolean;
}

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

  const isEditing = !!organization;

  // Заполнение формы при редактировании
  useEffect(() => {
    if (organization) {
      setName(organization.name);
      setSlug(organization.slug);
      setIsActive(organization.is_active);
    } else {
      setName('');
      setSlug('');
      setIsActive(true);
    }
  }, [organization, open]);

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
    onSubmit({ name, slug, is_active: isActive });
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
