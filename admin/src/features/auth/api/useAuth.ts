import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { useAppDispatch } from '@/app/store';
import { setUser, logout as logoutAction, setLoading } from '../authSlice';

// Флаг для использования mock данных (true = mock, false = API)
const USE_MOCK = true;

// Автоматическая установка mock токена при включённом USE_MOCK
if (USE_MOCK && !localStorage.getItem('auth_token')) {
    localStorage.setItem('auth_token', 'mock-token-auto');
}

// Mock пользователь (Super Admin)
const mockUser: UserData = {
    id: 1,
    name: 'Admin User',
    email: 'admin@docwise.local',
    tenant_id: null,
    is_super_admin: true,
    is_approved: true,
    roles: ['super_admin'],
    permissions: ['*'],
};

interface LoginCredentials {
    email: string;
    password: string;
}

interface UserData {
    id: number;
    name: string;
    email: string;
    tenant_id?: number | null;
    telegram_id?: string | null;
    is_super_admin?: boolean;
    is_approved?: boolean;
    roles: string[];
    permissions: string[];
}

interface LoginResponse {
    data: {
        success: boolean;
        user: UserData;
        token: string;
    };
}

interface ProfileResponse {
    data: {
        success: boolean;
        user: UserData;
    };
}

export function useLogin() {
    const dispatch = useAppDispatch();
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: async (credentials: LoginCredentials): Promise<LoginResponse['data']> => {
            if (USE_MOCK) {
                await new Promise((resolve) => setTimeout(resolve, 500));
                return {
                    success: true,
                    user: mockUser,
                    token: 'mock-token-' + Date.now(),
                };
            }

            const response = await api.post<LoginResponse>('/api/auth/login', credentials);
            return response.data.data;
        },
        onSuccess: (data) => {
            // Сохраняем токен в localStorage
            if (data.token) {
                localStorage.setItem('auth_token', data.token);
            }
            dispatch(setUser({
                id: data.user.id,
                name: data.user.name,
                email: data.user.email,
                tenant_id: data.user.tenant_id ?? null,
                is_super_admin: data.user.is_super_admin ?? false,
                is_approved: data.user.is_approved ?? true,
                roles: data.user.roles.map((name, idx) => ({ id: idx, name })),
            }));
            queryClient.invalidateQueries({ queryKey: ['auth'] });
        },
    });
}

export function useLogout() {
    const dispatch = useAppDispatch();
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: async () => {
            if (USE_MOCK) {
                await new Promise((resolve) => setTimeout(resolve, 200));
                return;
            }
            await api.post('/api/auth/logout');
        },
        onSuccess: () => {
            localStorage.removeItem('auth_token');
            dispatch(logoutAction());
            queryClient.clear();
        },
    });
}

export function useCurrentUser() {
    const dispatch = useAppDispatch();

    return useQuery({
        queryKey: ['auth', 'user'],
        queryFn: async () => {
            const token = localStorage.getItem('auth_token');
            if (!token) {
                dispatch(setLoading(false));
                throw new Error('No token');
            }

            if (USE_MOCK) {
                await new Promise((resolve) => setTimeout(resolve, 300));
                dispatch(setUser({
                    id: mockUser.id,
                    name: mockUser.name,
                    email: mockUser.email,
                    tenant_id: mockUser.tenant_id ?? null,
                    is_super_admin: mockUser.is_super_admin ?? false,
                    is_approved: mockUser.is_approved ?? true,
                    roles: mockUser.roles.map((name, idx) => ({ id: idx, name })),
                }));
                return mockUser;
            }

            try {
                const response = await api.get<ProfileResponse>('/api/auth/profile');
                const data = response.data.data;
                dispatch(setUser({
                    id: data.user.id,
                    name: data.user.name,
                    email: data.user.email,
                    tenant_id: data.user.tenant_id ?? null,
                    is_super_admin: data.user.is_super_admin ?? false,
                    is_approved: data.user.is_approved ?? true,
                    roles: data.user.roles.map((name, idx) => ({ id: idx, name })),
                }));
                return data.user;
            } catch {
                localStorage.removeItem('auth_token');
                dispatch(setLoading(false));
                throw new Error('Not authenticated');
            }
        },
        retry: false,
        staleTime: Infinity,
    });
}
