import { useState, useEffect } from 'react';
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { X, Trash2 } from 'lucide-react';
import { RolesSelect } from '@/features/users/components/RolesSelect';
import type { Document, UpdateDocumentDto, Role } from '../types';

interface DocumentFormSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  document: Document | null;
  onSubmit: (data: UpdateDocumentDto) => Promise<void>;
  onDelete?: (doc: Document) => void;
  isSubmitting?: boolean;
  roles?: Role[];
  isSuperAdmin?: boolean;
}

export function DocumentFormSheet({
  open,
  onOpenChange,
  document,
  onSubmit,
  onDelete,
  isSubmitting = false,
  roles = [],
  isSuperAdmin = false,
}: DocumentFormSheetProps) {
  const [name, setName] = useState('');
  const [selectedRoles, setSelectedRoles] = useState<number[]>([]);

  useEffect(() => {
    if (document) {
      setName(document.name);
      setSelectedRoles(document.roles.map((r) => r.id));
    } else {
      setName('');
      setSelectedRoles([]);
    }
  }, [document]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await onSubmit({
      name,
      roles: selectedRoles,
    });
  };

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="glass-panel border-white/10 bg-dark-900/95 backdrop-blur-xl w-full sm:max-w-lg [&>button]:hidden">
        <SheetHeader>
          <div className="flex items-start justify-between gap-4">
            <SheetTitle className="text-white text-xl">
              Редактировать документ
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

        <form onSubmit={handleSubmit} className="mt-6 space-y-6">
          {/* Название */}
          <div className="space-y-2">
            <Label htmlFor="name" className="text-slate-300">
              Название
            </Label>
            <Input
              id="name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Название документа"
              className="glass-input border-white/10 text-white"
              required
            />
          </div>

          {/* Роли доступа */}
          <div className="space-y-2">
            <Label className="text-slate-300">Роли</Label>
            <RolesSelect
              roles={roles}
              selectedIds={selectedRoles}
              onChange={setSelectedRoles}
              placeholder="Выберите роли..."
              showTenant={isSuperAdmin}
            />
          </div>

          {/* Информация о статусе */}
          {document && (
            <div className="p-4 rounded-xl bg-white/5 space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-slate-400">Статус обработки:</span>
                <span className="text-white">{document.rag_status}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-slate-400">Владелец:</span>
                <span className="text-white">{document.user.name}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-slate-400">Создан:</span>
                <span className="text-white">
                  {new Date(document.created_at).toLocaleDateString('ru-RU')}
                </span>
              </div>
              {document.rag_indexed_at && (
                <div className="flex justify-between text-sm">
                  <span className="text-slate-400">Обработан:</span>
                  <span className="text-white">
                    {new Date(document.rag_indexed_at).toLocaleDateString('ru-RU')}
                  </span>
                </div>
              )}
              {document.rag_error && (
                <div className="mt-2 p-2 rounded bg-red-500/10 text-red-400 text-sm">
                  {document.rag_error}
                </div>
              )}
            </div>
          )}

          {/* Кнопки */}
          <div className="flex gap-3 pt-4">
            {document && onDelete && (
              <Button
                type="button"
                variant="outline"
                onClick={() => {
                  onDelete(document);
                  onOpenChange(false);
                }}
                className="border-red-500/30 text-red-400 hover:bg-red-500/20"
              >
                <Trash2 className="w-4 h-4" />
              </Button>
            )}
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
              {isSubmitting ? 'Сохранение...' : 'Сохранить'}
            </Button>
          </div>
        </form>
      </SheetContent>
    </Sheet>
  );
}
