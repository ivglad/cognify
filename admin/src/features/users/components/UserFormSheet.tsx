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
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Loader2, X, Trash2 } from 'lucide-react';
import { useSelector } from 'react-redux';
import { selectIsSuperAdmin } from '@/features/auth/authSlice';
import { RolesSelect } from './RolesSelect';
import type { User, CreateUserDto, Role, Tenant } from '../types';

interface UserFormSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  user?: User | null;
  onSubmit: (data: CreateUserDto) => void;
  onDelete?: (user: User) => void;
  isSubmitting?: boolean;
  roles: Role[];
  tenants: Tenant[];
  currentUserId?: number;
}

export function UserFormSheet({
  open,
  onOpenChange,
  user,
  onSubmit,
  onDelete,
  isSubmitting,
  roles,
  tenants,
  currentUserId,
}: UserFormSheetProps) {
  const isSuperAdmin = useSelector(selectIsSuperAdmin);

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [tenantId, setTenantId] = useState<string>('');
  const [selectedRoles, setSelectedRoles] = useState<number[]>([]);
  const [isApproved, setIsApproved] = useState(true);
  const [isSuperAdminUser, setIsSuperAdminUser] = useState(false);

  const isEditing = !!user;

  // Нельзя снять одобрение у себя и у админа организации
  const isCurrentUser = user?.id === currentUserId;
  const isOrgAdmin = user?.is_org_admin ?? false;
  const approvalLocked = isCurrentUser || isOrgAdmin;

  // Заполнение формы при редактировании
  useEffect(() => {
    if (user) {
      setName(user.name);
      setEmail(user.email);
      setPassword('');
      setTenantId(user.tenant_id?.toString() || '');
      setSelectedRoles(user.roles.map((r) => r.id));
      setIsApproved(user.is_approved);
      setIsSuperAdminUser(user.is_super_admin);
    } else {
      setName('');
      setEmail('');
      setPassword('');
      setTenantId('');
      setSelectedRoles([]);
      setIsApproved(true);
      setIsSuperAdminUser(false);
    }
  }, [user, open]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    // При создании пароль обязателен
    if (!isEditing && !password) {
      return;
    }

    const data: CreateUserDto = {
      name,
      email,
      password,
      tenant_id: tenantId ? parseInt(tenantId, 10) : undefined,
      roles: selectedRoles,
      is_approved: approvalLocked || isApproved,
    };

    if (isSuperAdmin) {
      data.is_super_admin = isSuperAdminUser;
    }

    onSubmit(data);
  };

  const isValid = name && email && (isEditing || password);

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="glass-panel border-white/10 bg-dark-900/95 backdrop-blur-xl w-full sm:max-w-lg overflow-y-auto [&>button]:hidden">
        <SheetHeader>
          <div className="flex items-start justify-between gap-4">
            <SheetTitle className="text-white text-xl">
              {isEditing ? 'Редактировать пользователя' : 'Новый пользователь'}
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
          {/* Имя */}
          <div className="space-y-2">
            <Label htmlFor="name" className="text-slate-300">
              Имя
            </Label>
            <Input
              id="name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Иван Иванов"
              required
              className="glass-input border-white/10 text-white placeholder:text-slate-500"
            />
          </div>

          {/* Email */}
          <div className="space-y-2">
            <Label htmlFor="email" className="text-slate-300">
              Email
            </Label>
            <Input
              id="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="ivan@example.com"
              required
              className="glass-input border-white/10 text-white placeholder:text-slate-500"
            />
          </div>

          {/* Пароль */}
          <div className="space-y-2">
            <Label htmlFor="password" className="text-slate-300">
              Пароль {isEditing && <span className="text-slate-500">(оставьте пустым, чтобы не менять)</span>}
            </Label>
            <Input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder={isEditing ? '••••••••' : 'Минимум 8 символов'}
              required={!isEditing}
              minLength={8}
              className="glass-input border-white/10 text-white placeholder:text-slate-500"
            />
          </div>

          {/* Организация (только для Super Admin) */}
          {isSuperAdmin && (
            <div className="space-y-2">
              <Label htmlFor="tenant" className="text-slate-300">
                Организация
              </Label>
              <Select value={tenantId} onValueChange={setTenantId}>
                <SelectTrigger className="glass-input border-white/10 text-white">
                  <SelectValue placeholder="Выберите организацию" />
                </SelectTrigger>
                <SelectContent className="glass-panel border-white/10">
                  {tenants.map((tenant) => (
                    <SelectItem key={tenant.id} value={tenant.id.toString()}>
                      {tenant.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          )}

          {/* Роли */}
          <div className="space-y-2">
            <Label className="text-slate-300">Роли</Label>
            <RolesSelect
              roles={roles}
              selectedIds={selectedRoles}
              onChange={setSelectedRoles}
            />
          </div>

          {/* Одобрен */}
          <div className="flex items-center justify-between py-2">
            <div>
              <Label htmlFor="is_approved" className="text-slate-300">
                Одобрен
              </Label>
              <p className="text-xs text-slate-500 mt-1">
                Неодобренные пользователи не могут войти в систему
              </p>
            </div>
            <Switch
              id="is_approved"
              checked={approvalLocked || isApproved}
              onCheckedChange={setIsApproved}
              disabled={approvalLocked}
            />
          </div>

          {/* Super Admin (только для Super Admin) */}
          {isSuperAdmin && (
            <div className="flex items-center justify-between py-2 border-t border-white/10 pt-4">
              <div>
                <Label htmlFor="is_super_admin" className="text-slate-300">
                  Super Admin
                </Label>
                <p className="text-xs text-slate-500 mt-1">
                  Полный доступ ко всем организациям
                </p>
              </div>
              <Switch
                id="is_super_admin"
                checked={isSuperAdminUser}
                onCheckedChange={setIsSuperAdminUser}
              />
            </div>
          )}

          {/* Кнопки */}
          <div className="flex gap-3 pt-4">
            {isEditing && user && onDelete && user.id !== currentUserId && (
              <Button
                type="button"
                variant="outline"
                onClick={() => {
                  onDelete(user);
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
              disabled={isSubmitting || !isValid}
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
