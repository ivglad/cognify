import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { Loader2 } from 'lucide-react';

interface BulkDeleteUsersDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  count: number;
  onConfirm: () => void;
  isDeleting?: boolean;
}

export function BulkDeleteUsersDialog({
  open,
  onOpenChange,
  count,
  onConfirm,
  isDeleting,
}: BulkDeleteUsersDialogProps) {
  const getCountText = (n: number) => {
    if (n === 1) return '1 пользователя';
    if (n >= 2 && n <= 4) return `${n} пользователей`;
    return `${n} пользователей`;
  };

  return (
    <AlertDialog open={open} onOpenChange={onOpenChange}>
      <AlertDialogContent className="glass-panel border-white/10 bg-slate-900/95">
        <AlertDialogHeader>
          <AlertDialogTitle className="text-white">Удалить выбранных пользователей?</AlertDialogTitle>
          <AlertDialogDescription className="text-slate-400">
            Вы уверены, что хотите удалить{' '}
            <span className="font-medium text-white">{getCountText(count)}</span>?
            <br />
            <span className="text-red-400">
              Это действие необратимо. Все данные пользователей будут удалены.
            </span>
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel className="border-white/10 text-slate-300 hover:bg-white/10">
            Отмена
          </AlertDialogCancel>
          <AlertDialogAction
            onClick={onConfirm}
            disabled={isDeleting}
            className="bg-red-500 hover:bg-red-600 text-white"
          >
            {isDeleting && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
            Удалить
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
