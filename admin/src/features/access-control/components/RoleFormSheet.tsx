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
import { Checkbox } from '@/components/ui/checkbox';
import { ScrollArea } from '@/components/ui/scroll-area';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Loader2, X } from 'lucide-react';
import { useAppSelector } from '@/app/store';
import { selectIsSuperAdmin } from '@/features/auth';
import { useOrganizations } from '@/features/organizations';
import { useAvailablePermissions } from '../api';
import type { Role, CreateRoleDto, Permission } from '../types';

interface RoleFormSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  role?: Role | null;
  onSubmit: (data: CreateRoleDto) => void;
  isSubmitting?: boolean;
}

export function RoleFormSheet({
  open,
  onOpenChange,
  role,
  onSubmit,
  isSubmitting,
}: RoleFormSheetProps) {
  const isSuperAdmin = useAppSelector(selectIsSuperAdmin);

  const [name, setName] = useState('');
  const [guardName, setGuardName] = useState('web');
  const [tenantId, setTenantId] = useState<number | null>(null);
  const [selectedPermissions, setSelectedPermissions] = useState<number[]>([]);

  const isEditing = !!role;

  // Загрузка организаций для Super Admin
  const { data: orgsData } = useOrganizations({ per_page: 100 });
  const organizations = orgsData?.data ?? [];

  // Загрузка доступных разрешений
  const { data: availablePermissions = [] } = useAvailablePermissions(tenantId);

  // Заполнение формы при редактировании
  useEffect(() => {
    if (role) {
      setName(role.name);
      setGuardName(role.guard_name);
      setTenantId(role.tenant_id);
      setSelectedPermissions(role.permissions.map((p) => p.id));
    } else {
      setName('');
      setGuardName('web');
      setTenantId(null);
      setSelectedPermissions([]);
    }
  }, [role, open]);

  // Сброс выбранных разрешений при смене tenant
  useEffect(() => {
    if (!isEditing) {
      setSelectedPermissions([]);
    }
  }, [tenantId, isEditing]);

  const handlePermissionToggle = (permId: number, checked: boolean) => {
    if (checked) {
      setSelectedPermissions((prev) => [...prev, permId]);
    } else {
      setSelectedPermissions((prev) => prev.filter((id) => id !== permId));
    }
  };

  const handleSelectAllPermissions = () => {
    if (selectedPermissions.length === availablePermissions.length) {
      setSelectedPermissions([]);
    } else {
      setSelectedPermissions(availablePermissions.map((p) => p.id));
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit({
      name,
      guard_name: guardName,
      tenant_id: isSuperAdmin ? tenantId : undefined,
      permissions: selectedPermissions,
    });
  };

  // Группировка разрешений по префиксу
  const groupedPermissions = availablePermissions.reduce((acc, perm) => {
    const prefix = perm.name.split('.')[0];
    if (!acc[prefix]) acc[prefix] = [];
    acc[prefix].push(perm);
    return acc;
  }, {} as Record<string, Permission[]>);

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

          {/* Guard */}
          <div className="space-y-2">
            <Label htmlFor="guard_name" className="text-slate-300">
              Guard
            </Label>
            <Input
              id="guard_name"
              value={guardName}
              onChange={(e) => setGuardName(e.target.value)}
              placeholder="web"
              className="glass-input border-white/10 text-white placeholder:text-slate-500 font-mono"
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

          {/* Разрешения */}
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <Label className="text-slate-300">Разрешения</Label>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={handleSelectAllPermissions}
                className="text-xs text-primary-400 hover:text-primary-300"
              >
                {selectedPermissions.length === availablePermissions.length
                  ? 'Снять все'
                  : 'Выбрать все'}
              </Button>
            </div>
            <ScrollArea className="h-64 rounded-xl border border-white/10 bg-white/5 p-3">
              {Object.entries(groupedPermissions).map(([group, perms]) => (
                <div key={group} className="mb-4 last:mb-0">
                  <div className="text-xs font-semibold text-slate-400 uppercase mb-2">
                    {group}
                  </div>
                  <div className="space-y-2">
                    {perms.map((perm) => (
                      <label
                        key={perm.id}
                        className="flex items-center gap-3 cursor-pointer hover:bg-white/5 p-2 rounded-lg -mx-2"
                      >
                        <Checkbox
                          checked={selectedPermissions.includes(perm.id)}
                          onCheckedChange={(checked) =>
                            handlePermissionToggle(perm.id, !!checked)
                          }
                          className="border-white/20 data-[state=checked]:bg-primary-500 data-[state=checked]:border-primary-500"
                        />
                        <span className="text-sm text-white">{perm.name}</span>
                        {perm.tenant_id && (
                          <span className="text-xs text-slate-500 ml-auto">
                            {perm.tenant?.name}
                          </span>
                        )}
                      </label>
                    ))}
                  </div>
                </div>
              ))}
              {availablePermissions.length === 0 && (
                <div className="text-center text-slate-500 py-8">
                  Нет доступных разрешений
                </div>
              )}
            </ScrollArea>
            <p className="text-xs text-slate-500">
              Выбрано: {selectedPermissions.length} из {availablePermissions.length}
            </p>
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
