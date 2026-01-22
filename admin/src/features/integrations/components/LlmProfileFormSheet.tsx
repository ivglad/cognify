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
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectLabel,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Loader2, X } from 'lucide-react';
import type { LlmRoutingProfile, CreateLlmProfileDto, UpdateLlmProfileDto } from '../types';
import { useAvailableModels } from '../api';

interface LlmProfileFormSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  profile?: LlmRoutingProfile | null;
  onSubmit: (data: CreateLlmProfileDto | UpdateLlmProfileDto) => void;
  isSubmitting?: boolean;
}

export function LlmProfileFormSheet({
  open,
  onOpenChange,
  profile,
  onSubmit,
  isSubmitting,
}: LlmProfileFormSheetProps) {
  const [modelName, setModelName] = useState('');
  const [priority, setPriority] = useState(10);
  const [isEnabled, setIsEnabled] = useState(true);

  const { data: availableModels, isLoading: modelsLoading } = useAvailableModels();

  const isEditing = !!profile;
  const isSystem = profile?.is_system ?? false;

  // Заполнение формы при редактировании
  useEffect(() => {
    if (profile) {
      setModelName(profile.model_name);
      setPriority(profile.priority);
      setIsEnabled(profile.is_enabled);
    } else {
      setModelName('');
      setPriority(10);
      setIsEnabled(true);
    }
  }, [profile, open]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (isEditing) {
      const data: UpdateLlmProfileDto = { priority };
      if (!isSystem) {
        data.model_name = modelName;
        data.is_enabled = isEnabled;
      }
      onSubmit(data);
    } else {
      onSubmit({ model_name: modelName, priority });
    }
  };

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="glass-panel border-white/10 bg-dark-900/95 backdrop-blur-xl w-full sm:max-w-lg overflow-y-auto [&>button]:hidden">
        <SheetHeader>
          <div className="flex items-start justify-between gap-4">
            <SheetTitle className="text-white text-xl">
              {isEditing ? 'Редактировать модель' : 'Добавить модель'}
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
          {/* Название модели */}
          <div className="space-y-2">
            <Label htmlFor="model_name" className="text-slate-300">
              Модель
            </Label>
            <Select 
              value={modelName} 
              onValueChange={setModelName} 
              disabled={isEditing && isSystem}
            >
              <SelectTrigger className="glass-input border-white/10 text-white">
                <SelectValue placeholder={modelsLoading ? 'Загрузка...' : 'Выберите модель'} />
              </SelectTrigger>
              <SelectContent className="glass-panel border-white/10 bg-dark-800 max-h-[300px]">
                {/* Proxy модели */}
                {availableModels?.proxy && availableModels.proxy.length > 0 && (
                  <SelectGroup>
                    <SelectLabel className="text-slate-400 text-xs px-2">LLM Proxy</SelectLabel>
                    {availableModels.proxy.map((model) => (
                      <SelectItem 
                        key={model.name} 
                        value={model.name} 
                        className="text-white hover:bg-white/10"
                      >
                        {model.label}
                      </SelectItem>
                    ))}
                  </SelectGroup>
                )}
                {/* Системные модели Yandex */}
                {availableModels?.system && availableModels.system.length > 0 && (
                  <SelectGroup>
                    <SelectLabel className="text-slate-400 text-xs px-2">Системные (Yandex)</SelectLabel>
                    {availableModels.system.map((model) => (
                      <SelectItem 
                        key={model.name} 
                        value={model.name} 
                        className="text-white hover:bg-white/10"
                      >
                        {model.label}
                      </SelectItem>
                    ))}
                  </SelectGroup>
                )}
              </SelectContent>
            </Select>
            {!isEditing && (
              <p className="text-xs text-slate-500">
                Показаны только доступные модели из LLM Proxy
              </p>
            )}
            {isSystem && (
              <p className="text-xs text-amber-400">
                Системные модели нельзя переименовать
              </p>
            )}
          </div>

          {/* Приоритет */}
          <div className="space-y-2">
            <Label htmlFor="priority" className="text-slate-300">
              Приоритет
            </Label>
            <Input
              id="priority"
              type="number"
              min={0}
              value={priority}
              onChange={(e) => setPriority(parseInt(e.target.value) || 0)}
              className="glass-input border-white/10 text-white w-32"
            />
            <p className="text-xs text-slate-500">
              Меньшее значение = выше приоритет. Модели с приоритетом 0 используются первыми.
            </p>
          </div>

          {/* Активна */}
          {isEditing && (
            <div className="flex items-center justify-between py-2">
              <div>
                <Label htmlFor="is_enabled" className="text-slate-300">
                  Активна
                </Label>
                <p className="text-xs text-slate-500 mt-1">
                  {isSystem
                    ? 'Системные модели нельзя отключить'
                    : 'Неактивные модели не используются для запросов'}
                </p>
              </div>
              <Switch
                id="is_enabled"
                checked={isEnabled}
                onCheckedChange={setIsEnabled}
                disabled={isSystem}
              />
            </div>
          )}

          {/* Статистика (только при редактировании) */}
          {isEditing && profile && (
            <div className="p-4 rounded-xl bg-white/5 border border-white/10 space-y-3">
              <h4 className="text-sm font-medium text-slate-300">Статистика</h4>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <div className="text-xs text-slate-500">Запросов</div>
                  <div className="text-lg font-semibold text-white">
                    {profile.requests_count.toLocaleString('ru-RU')}
                  </div>
                </div>
                <div>
                  <div className="text-xs text-slate-500">Токенов</div>
                  <div className="text-lg font-semibold text-white">
                    {profile.tokens_count.toLocaleString('ru-RU')}
                  </div>
                </div>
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
              disabled={isSubmitting || !modelName}
              className="flex-1 bg-primary-500 hover:bg-primary-600 text-white"
            >
              {isSubmitting && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
              {isEditing ? 'Сохранить' : 'Добавить'}
            </Button>
          </div>
        </form>
      </SheetContent>
    </Sheet>
  );
}
