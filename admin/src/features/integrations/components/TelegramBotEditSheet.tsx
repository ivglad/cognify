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
import { Loader2, X, Eye, EyeOff, AlertTriangle, RotateCcw } from 'lucide-react';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog';
import type { TelegramBot, UpdateTelegramBotDto } from '../types';

interface TelegramBotEditSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  bot: TelegramBot | null;
  onSubmit: (data: UpdateTelegramBotDto) => void;
  onReset?: (id: number) => void;
  isSubmitting?: boolean;
  isResetting?: boolean;
}

export function TelegramBotEditSheet({
  open,
  onOpenChange,
  bot,
  onSubmit,
  onReset,
  isSubmitting,
  isResetting,
}: TelegramBotEditSheetProps) {
  const [botToken, setBotToken] = useState('');
  const [botUsername, setBotUsername] = useState('');
  const [isActive, setIsActive] = useState(false);
  const [showToken, setShowToken] = useState(false);

  // Заполнение формы при открытии
  useEffect(() => {
    if (bot) {
      setBotToken('');
      setBotUsername(bot.bot_username ?? '');
      setIsActive(bot.is_active);
      setShowToken(false);
    }
  }, [bot, open]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const data: UpdateTelegramBotDto = {
      bot_username: botUsername || undefined,
      is_active: isActive,
    };
    // Отправляем токен только если он был изменён
    if (botToken) {
      data.bot_token = botToken;
    }
    onSubmit(data);
  };

  // Нельзя активировать без токена
  const canActivate = bot?.is_configured || botToken.length > 0;

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="glass-panel border-white/10 bg-dark-900/95 backdrop-blur-xl w-full sm:max-w-lg overflow-y-auto [&>button]:hidden">
        <SheetHeader>
          <div className="flex items-start justify-between gap-4">
            <SheetTitle className="text-white text-xl">
              Настройки Telegram бота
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

        {bot && (
          <form onSubmit={handleSubmit} className="mt-8 space-y-6">
            {/* Организация */}
            {bot.tenant && (
              <div className="space-y-2">
                <Label className="text-slate-300">Организация</Label>
                <div className="glass-input border-white/10 text-slate-400 px-3 py-2 rounded-md">
                  {bot.tenant.name}
                </div>
              </div>
            )}

            {/* Bot Token */}
            <div className="space-y-2">
              <Label htmlFor="bot_token" className="text-slate-300">
                Bot Token
              </Label>
              <div className="relative">
                <Input
                  id="bot_token"
                  type={showToken ? 'text' : 'password'}
                  value={botToken}
                  onChange={(e) => setBotToken(e.target.value)}
                  placeholder={bot.is_configured ? '••••••••••••••••' : 'Введите токен бота'}
                  className="glass-input border-white/10 text-white placeholder:text-slate-500 pr-10 font-mono"
                />
                <button
                  type="button"
                  onClick={() => setShowToken(!showToken)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white"
                >
                  {showToken ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
              <p className="text-xs text-slate-500">
                Получите токен у @BotFather в Telegram
              </p>
            </div>

            {/* Bot Username */}
            <div className="space-y-2">
              <Label htmlFor="bot_username" className="text-slate-300">
                Username бота
              </Label>
              <div className="relative">
                <span className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500">@</span>
                <Input
                  id="bot_username"
                  value={botUsername}
                  onChange={(e) => setBotUsername(e.target.value.replace(/^@/, ''))}
                  placeholder="my_bot"
                  className="glass-input border-white/10 text-white placeholder:text-slate-500 pl-8"
                />
              </div>
            </div>

            {/* Активен */}
            <div className="flex items-center justify-between py-2">
              <div>
                <Label htmlFor="is_active" className="text-slate-300">
                  Активен
                </Label>
                <p className="text-xs text-slate-500 mt-1">
                  {canActivate
                    ? 'Бот будет принимать сообщения'
                    : 'Сначала укажите токен бота'}
                </p>
              </div>
              <Switch
                id="is_active"
                checked={isActive}
                onCheckedChange={setIsActive}
                disabled={!canActivate}
              />
            </div>

            {/* Ошибка */}
            {bot.last_error_at && (
              <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/20">
                <div className="flex items-center gap-2 text-red-400 mb-2">
                  <AlertTriangle className="w-4 h-4" />
                  <span className="font-medium">Последняя ошибка</span>
                </div>
                <p className="text-sm text-red-300">{bot.last_error_message}</p>
                <p className="text-xs text-red-400/60 mt-1">
                  {new Date(bot.last_error_at).toLocaleString('ru-RU')}
                </p>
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
                disabled={isSubmitting}
                className="flex-1 bg-primary-500 hover:bg-primary-600 text-white"
              >
                {isSubmitting && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
                Сохранить
              </Button>
            </div>

            {/* Сброс настроек */}
            {bot.is_configured && (
              <div className="pt-4 border-t border-white/5">
                <AlertDialog>
                  <AlertDialogTrigger asChild>
                    <Button
                      type="button"
                      variant="outline"
                      disabled={isResetting}
                      className="w-full border-red-500/20 text-red-400 hover:bg-red-500/10 hover:text-red-300"
                    >
                      {isResetting
                        ? <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                        : <RotateCcw className="w-4 h-4 mr-2" />
                      }
                      Сбросить настройки
                    </Button>
                  </AlertDialogTrigger>
                  <AlertDialogContent className="glass-panel border-white/10 bg-dark-900/95">
                    <AlertDialogHeader>
                      <AlertDialogTitle className="text-white">Сбросить настройки бота?</AlertDialogTitle>
                      <AlertDialogDescription className="text-slate-400">
                        Токен, username и все настройки бота будут удалены. Бот перестанет отвечать на сообщения.
                        Это действие нельзя отменить.
                      </AlertDialogDescription>
                    </AlertDialogHeader>
                    <AlertDialogFooter>
                      <AlertDialogCancel className="border-white/10 text-slate-300 hover:bg-white/10">
                        Отмена
                      </AlertDialogCancel>
                      <AlertDialogAction
                        onClick={() => onReset?.(bot.id)}
                        className="bg-red-600 hover:bg-red-700 text-white"
                      >
                        Сбросить
                      </AlertDialogAction>
                    </AlertDialogFooter>
                  </AlertDialogContent>
                </AlertDialog>
              </div>
            )}
          </form>
        )}
      </SheetContent>
    </Sheet>
  );
}
