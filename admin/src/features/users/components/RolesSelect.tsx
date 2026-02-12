import { Check, ChevronsUpDown, X } from 'lucide-react';
import { useState } from 'react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import type { Role } from '../types';

interface RolesSelectProps {
  roles: Role[];
  selectedIds: number[];
  onChange: (ids: number[]) => void;
  disabled?: boolean;
  placeholder?: string;
}

export function RolesSelect({
  roles,
  selectedIds,
  onChange,
  disabled,
  placeholder = 'Выберите роли...',
}: RolesSelectProps) {
  const [open, setOpen] = useState(false);

  const selectedRoles = roles.filter((role) => selectedIds.includes(role.id));

  const toggleRole = (roleId: number) => {
    if (selectedIds.includes(roleId)) {
      onChange(selectedIds.filter((id) => id !== roleId));
    } else {
      onChange([...selectedIds, roleId]);
    }
  };

  const removeRole = (roleId: number, e: React.MouseEvent) => {
    e.stopPropagation();
    onChange(selectedIds.filter((id) => id !== roleId));
  };

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button
          variant="outline"
          role="combobox"
          aria-expanded={open}
          disabled={disabled}
          className={cn(
            'w-full justify-between glass-input border-white/10 text-white hover:bg-white/5 h-auto min-h-10',
            !selectedIds.length && 'text-slate-500'
          )}
        >
          {selectedRoles.length > 0 ? (
            <div className="flex flex-wrap gap-1 max-w-[90%]">
              {selectedRoles.map((role) => (
                <span
                  key={role.id}
                  className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-primary-500/20 text-primary-400 text-xs"
                >
                  {role.name}
                  <X
                    className="w-3 h-3 cursor-pointer hover:text-white"
                    onClick={(e) => removeRole(role.id, e)}
                  />
                </span>
              ))}
            </div>
          ) : (
            placeholder
          )}
          <ChevronsUpDown className="ml-2 h-4 w-4 shrink-0 opacity-50" />
        </Button>
      </PopoverTrigger>
      <PopoverContent className="p-0 glass-panel border-white/10" align="start">
        <div className="max-h-60 overflow-auto">
          {roles.length === 0 ? (
            <div className="p-4 text-center text-slate-500 text-sm">
              Нет доступных ролей
            </div>
          ) : (
            roles.map((role) => (
              <div
                key={role.id}
                onClick={() => toggleRole(role.id)}
                className={cn(
                  'flex items-center gap-2 px-4 py-2 cursor-pointer hover:bg-white/5 transition',
                  selectedIds.includes(role.id) && 'bg-primary-500/10'
                )}
              >
                <div
                  className={cn(
                    'w-4 h-4 rounded border flex items-center justify-center',
                    selectedIds.includes(role.id)
                      ? 'bg-primary-500 border-primary-500'
                      : 'border-white/20'
                  )}
                >
                  {selectedIds.includes(role.id) && (
                    <Check className="w-3 h-3 text-white" />
                  )}
                </div>
                <span className="text-white text-sm">{role.name}</span>
              </div>
            ))
          )}
        </div>
      </PopoverContent>
    </Popover>
  );
}
