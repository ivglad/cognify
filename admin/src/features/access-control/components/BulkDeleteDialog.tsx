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

interface BulkDeleteDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  count: number;
  itemType: string;
  description?: string;
  onConfirm: () => void;
  isDeleting?: boolean;
}

export function BulkDeleteDialog({
  open,
  onOpenChange,
  count,
  itemType,
  description,
  onConfirm,
  isDeleting,
}: BulkDeleteDialogProps) {
  return (
    <AlertDialog open={open} onOpenChange={onOpenChange}>
      <AlertDialogContent className="glass-panel border-white/10 bg-slate-900/95">
        <AlertDialogHeader>
          <AlertDialogTitle className="text-white">
            Удалить выбранные {itemType}?
          </AlertDialogTitle>
          <AlertDialogDescription className="text-slate-400">
            Вы уверены, что хотите удалить{' '}
            <span className="font-medium text-white">{count}</span> {itemType}?
            {description && (
              <>
                <br />
                <span className="text-amber-400">{description}</span>
              </>
            )}
            <br />
            <span className="text-red-400">Это действие необратимо.</span>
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
            Удалить ({count})
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
