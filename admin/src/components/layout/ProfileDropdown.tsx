import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuItem,
    DropdownMenuLabel,
    DropdownMenuSeparator,
    DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { ChevronDown, LogOut, User as UserIcon, Settings } from 'lucide-react';
import { useCurrentUser, useLogout } from '@/features/auth';

export function ProfileDropdown() {
    const { data: user } = useCurrentUser();
    const logout = useLogout();

    return (
        <DropdownMenu>
            <DropdownMenuTrigger className="flex items-center gap-3 p-1.5 rounded-xl hover:bg-white/5 transition outline-none group text-left">
                <div className="h-9 w-9 rounded-full bg-gradient-to-br from-primary-500 to-purple-600 flex items-center justify-center text-white font-bold text-sm ring-2 ring-white/10 group-focus-visible:ring-primary-500">
                    {user?.name?.charAt(0) || 'A'}
                </div>
                <span className="hidden lg:flex lg:items-center">
                    <span className="ml-2 text-sm font-semibold leading-6 text-white group-hover:text-primary-400 transition-colors">
                        {user?.name || 'Admin'}
                    </span>
                    <ChevronDown className="ml-2 h-4 w-4 text-slate-400 group-hover:text-white transition-colors" />
                </span>
            </DropdownMenuTrigger>

            <DropdownMenuContent align="end" className="w-56 glass-panel border-white/10 bg-dark-900/90 backdrop-blur-xl text-slate-200">
                <DropdownMenuLabel className="font-normal">
                    <div className="flex flex-col space-y-1">
                        <p className="text-sm font-medium leading-none text-white">{user?.name}</p>
                        <p className="text-xs leading-none text-slate-400 truncate">{user?.email}</p>
                    </div>
                </DropdownMenuLabel>
                <DropdownMenuSeparator className="bg-white/10" />
                <DropdownMenuItem className="focus:bg-white/10 focus:text-white cursor-pointer rounded-lg">
                    <UserIcon className="mr-2 h-4 w-4" />
                    <span>Профиль</span>
                </DropdownMenuItem>
                <DropdownMenuItem className="focus:bg-white/10 focus:text-white cursor-pointer rounded-lg">
                    <Settings className="mr-2 h-4 w-4" />
                    <span>Настройки</span>
                </DropdownMenuItem>
                <DropdownMenuSeparator className="bg-white/10" />
                <DropdownMenuItem
                    onClick={() => logout.mutate()}
                    className="focus:bg-red-500/10 focus:text-red-400 text-red-400 cursor-pointer rounded-lg"
                >
                    <LogOut className="mr-2 h-4 w-4" />
                    <span>Выйти</span>
                </DropdownMenuItem>
            </DropdownMenuContent>
        </DropdownMenu>
    );
}
