import { Check, ChevronsUpDown, X, Search } from 'lucide-react';
import { useState, useMemo } from 'react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import type { RoleUser } from '../types';

interface UsersSelectProps {
  users: RoleUser[];
  selectedIds: number[];
  onChange: (ids: number[]) => void;
  disabled?: boolean;
  placeholder?: string;
}

export function UsersSelect({
  users,
  selectedIds,
  onChange,
  disabled,
  placeholder = 'Выберите пользователей...',
}: UsersSelectProps) {
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState('');

  const selectedUsers = users.filter((user) => selectedIds.includes(user.id));

  const filteredUsers = useMemo(() => {
    if (!search) return users;
    const lowerSearch = search.toLowerCase();
    return users.filter(
      (user) =>
        user.name.toLowerCase().includes(lowerSearch) ||
        user.email.toLowerCase().includes(lowerSearch)
    );
  }, [users, search]);

  const toggleUser = (userId: number) => {
    if (selectedIds.includes(userId)) {
      onChange(selectedIds.filter((id) => id !== userId));
    } else {
      onChange([...selectedIds, userId]);
    }
  };

  const removeUser = (userId: number, e: React.MouseEvent) => {
    e.stopPropagation();
    onChange(selectedIds.filter((id) => id !== userId));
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
          {selectedUsers.length > 0 ? (
            <div className="flex flex-wrap gap-1 max-w-[90%]">
              {selectedUsers.map((user) => (
                <span
                  key={user.id}
                  className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-primary-500/20 text-primary-400 text-xs"
                >
                  {user.name}
                  <X
                    className="w-3 h-3 cursor-pointer hover:text-white"
                    onClick={(e) => removeUser(user.id, e)}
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
        {/* Поиск */}
        <div className="p-2 border-b border-white/10">
          <div className="relative">
            <Search className="absolute left-2 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Поиск по имени или email..."
              className="pl-8 h-8 glass-input border-white/10 text-white text-sm placeholder:text-slate-500"
            />
          </div>
        </div>
        <div className="max-h-60 overflow-auto">
          {filteredUsers.length === 0 ? (
            <div className="p-4 text-center text-slate-500 text-sm">
              {users.length === 0 ? 'Нет доступных пользователей' : 'Ничего не найдено'}
            </div>
          ) : (
            filteredUsers.map((user) => (
              <div
                key={user.id}
                onClick={() => toggleUser(user.id)}
                className={cn(
                  'flex items-center gap-2 px-4 py-2 cursor-pointer hover:bg-white/5 transition',
                  selectedIds.includes(user.id) && 'bg-primary-500/10'
                )}
              >
                <div
                  className={cn(
                    'w-4 h-4 rounded border flex items-center justify-center shrink-0',
                    selectedIds.includes(user.id)
                      ? 'bg-primary-500 border-primary-500'
                      : 'border-white/20'
                  )}
                >
                  {selectedIds.includes(user.id) && (
                    <Check className="w-3 h-3 text-white" />
                  )}
                </div>
                <div className="flex flex-col min-w-0">
                  <span className="text-white text-sm truncate">{user.name}</span>
                  <span className="text-slate-500 text-xs truncate">{user.email}</span>
                </div>
              </div>
            ))
          )}
        </div>
      </PopoverContent>
    </Popover>
  );
}
