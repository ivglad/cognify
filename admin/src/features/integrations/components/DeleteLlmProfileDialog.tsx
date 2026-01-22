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
import type { LlmRoutingProfile } from '../types';

interface DeleteLlmProfileDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  profile: LlmRoutingProfile | null;
  onConfirm: () => void;
  isDeleting?: boolean;
}

export function DeleteLlmProfileDialog({
  open,
  onOpenChange,
  profile,
  onConfirm,
  isDeleting,
}: DeleteLlmProfileDialogProps) {
  return (
    <AlertDialog open={open} onOpenChange={onOpenChange}>
      <AlertDialogContent className="glass-panel border-white/10 bg-slate-900/95">
        <AlertDialogHeader>
          <AlertDialogTitle className="text-white">Удалить модель?</AlertDialogTitle>
          <AlertDialogDescription className="text-slate-400">
            Вы уверены, что хотите удалить модель{' '}
            <span className="font-medium text-white">{profile?.model_name}</span>?
            <br />
            <span className="text-amber-400">
              Статистика использования будет сохранена.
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
