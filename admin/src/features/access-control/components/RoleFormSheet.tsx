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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Loader2, X, Trash2 } from 'lucide-react';
import { useAppSelector } from '@/app/store';
import { selectIsSuperAdmin } from '@/features/auth';
import { useOrganizations } from '@/features/organizations';
import { useAvailableUsers } from '../api';
import { UsersSelect } from './UsersSelect';
import type { Role, CreateRoleDto } from '../types';

interface RoleFormSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  role?: Role | null;
  onSubmit: (data: CreateRoleDto) => void;
  onDelete?: (role: Role) => void;
  isSubmitting?: boolean;
}

export function RoleFormSheet({
  open,
  onOpenChange,
  role,
  onSubmit,
  onDelete,
  isSubmitting,
}: RoleFormSheetProps) {
  const isSuperAdmin = useAppSelector(selectIsSuperAdmin);

  const [name, setName] = useState('');
  const [tenantId, setTenantId] = useState<number | null>(null);
  const [selectedUsers, setSelectedUsers] = useState<number[]>([]);

  const isEditing = !!role;

  // Загрузка организаций для Super Admin
  const { data: orgsData } = useOrganizations({ per_page: 100 });
  const organizations = orgsData?.data ?? [];

  // Загрузка доступных пользователей
  const { data: availableUsers = [] } = useAvailableUsers(tenantId);

  // Заполнение формы при редактировании
  useEffect(() => {
    if (role) {
      setName(role.name);
      setTenantId(role.tenant_id);
      setSelectedUsers(role.users.map((u) => u.id));
    } else {
      setName('');
      setTenantId(null);
      setSelectedUsers([]);
    }
  }, [role, open]);

  // Сброс выбранных пользователей при смене tenant
  useEffect(() => {
    if (!isEditing) {
      setSelectedUsers([]);
    }
  }, [tenantId, isEditing]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit({
      name,
      guard_name: 'web',
      tenant_id: isSuperAdmin ? tenantId : undefined,
      users: selectedUsers,
    });
  };

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="glass-panel border-white/10 bg-dark-900/95 backdrop-blur-xl w-full sm:max-w-lg overflow-y-auto [&>button]:hidden">
        <SheetHeader>
          <div className="flex items-start justify-between gap-4">
            <SheetTitle className="text-white text-xl">
              {isEditing ? 'Редактировать роль' : 'Новая роль'}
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
              onChange={(e) => setName(e.target.value)}
              placeholder="manager"
              required
              className="glass-input border-white/10 text-white placeholder:text-slate-500"
            />
          </div>

          {/* Организация (только для Super Admin) */}
          {isSuperAdmin && (
            <div className="space-y-2">
              <Label className="text-slate-300">Организация</Label>
              <Select
                value={tenantId?.toString() ?? 'global'}
                onValueChange={(v) => setTenantId(v === 'global' ? null : parseInt(v))}
              >
                <SelectTrigger className="glass-input border-white/10 text-white">
                  <SelectValue placeholder="Выберите организацию" />
                </SelectTrigger>
                <SelectContent className="glass-panel border-white/10 bg-dark-800">
                  <SelectItem value="global" className="text-primary-400 hover:bg-white/10">
                    Глобальная роль
                  </SelectItem>
                  {organizations.map((org) => (
                    <SelectItem
                      key={org.id}
                      value={org.id.toString()}
                      className="text-white hover:bg-white/10"
                    >
                      {org.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <p className="text-xs text-slate-500">
                Глобальные роли доступны во всех организациях
              </p>
            </div>
          )}

          {/* Пользователи */}
          <div className="space-y-2">
            <Label className="text-slate-300">Пользователи</Label>
            <UsersSelect
              users={availableUsers}
              selectedIds={selectedUsers}
              onChange={setSelectedUsers}
            />
            <p className="text-xs text-slate-500">
              Выбрано: {selectedUsers.length}
            </p>
          </div>

          {/* Кнопки */}
          <div className="flex gap-3 pt-4">
            {isEditing && role && onDelete &&
              !['админ', 'пользователь'].includes(role.name.toLowerCase()) && (
              <Button
                type="button"
                variant="outline"
                onClick={() => {
                  onDelete(role);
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
              disabled={isSubmitting || !name}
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
