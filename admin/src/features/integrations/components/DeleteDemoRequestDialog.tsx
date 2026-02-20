import { useState } from 'react';
import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { Button } from '@/components/ui/button';
import { Loader2, Shield, ShieldOff, ShieldAlert, Trash2 } from 'lucide-react';
import type { DemoRequestItem } from '../types';

interface DeleteDemoRequestDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  request: DemoRequestItem | null;
  onBlock: () => Promise<void>;
  onUnblock: () => Promise<void>;
  onForceDelete: () => Promise<void>;
  isBlocking?: boolean;
  isDeleting?: boolean;
}

export function DeleteDemoRequestDialog({
  open,
  onOpenChange,
  request,
  onBlock,
  onUnblock,
  onForceDelete,
  isBlocking,
  isDeleting,
}: DeleteDemoRequestDialogProps) {
  const [confirmDelete, setConfirmDelete] = useState(false);

  const isBlocked = request?.tenant?.is_active === false || request?.status === 'rejected';

  const handleOpenChange = (value: boolean) => {
    if (!value) setConfirmDelete(false);
    onOpenChange(value);
  };

  return (
    <AlertDialog open={open} onOpenChange={handleOpenChange}>
      <AlertDialogContent className="glass-panel border-white/10 bg-dark-900/95 max-w-md">
        <AlertDialogHeader>
          <div className="flex items-center gap-2">
            <ShieldAlert className="w-5 h-5 text-amber-400" />
            <AlertDialogTitle className="text-white">Управление доступом</AlertDialogTitle>
          </div>
          <AlertDialogDescription className="text-slate-400">
            <span className="text-white font-medium">{request?.email_normalized}</span>
            {request?.company ? <span className="text-slate-500"> &mdash; {request.company}</span> : null}
          </AlertDialogDescription>
        </AlertDialogHeader>

        {!confirmDelete ? (
          <div className="space-y-3 py-1">
            {/* Блок / Разблок */}
            {isBlocked ? (
              <div className="rounded-xl border border-emerald-500/20 p-4 space-y-2">
                <div className="flex items-center gap-2">
                  <Shield className="w-4 h-4 text-emerald-400" />
                  <span className="text-sm font-medium text-white">Разблокировать доступ</span>
                </div>
                <p className="text-xs text-slate-500">
                  Восстановит доступ для организации, статус вернётся в «выдан».
                </p>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={async (e) => { e.preventDefault(); await onUnblock(); }}
                  disabled={isBlocking || isDeleting}
                  className="w-full border-emerald-500/30 text-emerald-400 hover:bg-emerald-500/10 hover:border-emerald-500/50"
                >
                  {isBlocking && <Loader2 className="mr-2 h-3.5 w-3.5 animate-spin" />}
                  <Shield className="mr-2 h-3.5 w-3.5" />
                  Разблокировать
                </Button>
              </div>
            ) : (
              <div className="rounded-xl border border-amber-500/20 p-4 space-y-2">
                <div className="flex items-center gap-2">
                  <ShieldOff className="w-4 h-4 text-amber-400" />
                  <span className="text-sm font-medium text-white">Заблокировать доступ</span>
                </div>
                <p className="text-xs text-slate-500">
                  Тенант остаётся, но войти будет невозможно. Можно разблокировать позже.
                </p>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={async (e) => { e.preventDefault(); await onBlock(); }}
                  disabled={isBlocking || isDeleting}
                  className="w-full border-amber-500/30 text-amber-400 hover:bg-amber-500/10 hover:border-amber-500/50"
                >
                  {isBlocking && <Loader2 className="mr-2 h-3.5 w-3.5 animate-spin" />}
                  <ShieldOff className="mr-2 h-3.5 w-3.5" />
                  Заблокировать
                </Button>
              </div>
            )}

            {/* Полное удаление — запускает шаг подтверждения */}
            <div className="rounded-xl border border-red-500/20 p-4 space-y-2">
              <div className="flex items-center gap-2">
                <Trash2 className="w-4 h-4 text-red-400" />
                <span className="text-sm font-medium text-white">Удалить полностью</span>
              </div>
              <p className="text-xs text-slate-500">
                Удаляет тенанта, пользователя и все данные без возможности восстановления.
                Позволяет повторно выдать доступ на тот же email.
              </p>
              <Button
                variant="outline"
                size="sm"
                onClick={(e) => { e.preventDefault(); setConfirmDelete(true); }}
                disabled={isBlocking || isDeleting}
                className="w-full border-red-500/30 text-red-400 hover:bg-red-500/10 hover:border-red-500/50"
              >
                <Trash2 className="mr-2 h-3.5 w-3.5" />
                Удалить всё
              </Button>
            </div>
          </div>
        ) : (
          /* Шаг подтверждения */
          <div className="space-y-4 py-1">
            <div className="rounded-xl border border-red-500/30 bg-red-500/5 p-4">
              <p className="text-sm text-red-300 font-medium">Необратимое действие</p>
              <p className="mt-1 text-xs text-slate-400">
                Будут удалены: тенант, пользователь, все документы и чаты.
                Заявка будет удалена — email <span className="text-white">{request?.email_normalized}</span> можно будет использовать снова.
              </p>
            </div>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setConfirmDelete(false)}
                className="flex-1 border-white/10 text-slate-300 hover:bg-white/10"
              >
                Назад
              </Button>
              <Button
                size="sm"
                onClick={async (e) => { e.preventDefault(); await onForceDelete(); }}
                disabled={isDeleting}
                className="flex-1 bg-red-500 hover:bg-red-600 text-white border-0"
              >
                {isDeleting && <Loader2 className="mr-2 h-3.5 w-3.5 animate-spin" />}
                Да, удалить
              </Button>
            </div>
          </div>
        )}

        <AlertDialogFooter>
          <AlertDialogCancel className="border-white/10 text-slate-300 hover:bg-white/10">
            Закрыть
          </AlertDialogCancel>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
