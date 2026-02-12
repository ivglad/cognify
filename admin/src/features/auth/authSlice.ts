import { createSlice, type PayloadAction } from '@reduxjs/toolkit';

export interface User {
    id: number;
    name: string;
    email: string;
    tenant_id: number | null;
    tenant: { id: number; name: string } | null;
    is_super_admin: boolean;
    is_approved: boolean;
    roles: { id: number; name: string }[];
}

interface AuthState {
    user: User | null;
    isAuthenticated: boolean;
    isLoading: boolean;
    selectedTenantId: number | null;
}

const initialState: AuthState = {
    user: null,
    isAuthenticated: false,
    isLoading: true,
    selectedTenantId: null,
};

const authSlice = createSlice({
    name: 'auth',
    initialState,
    reducers: {
        setUser: (state, action: PayloadAction<User>) => {
            state.user = action.payload;
            state.isAuthenticated = true;
            state.isLoading = false;
            // Auto-select tenant for non-super admins
            if (!action.payload.is_super_admin && action.payload.tenant_id) {
                state.selectedTenantId = action.payload.tenant_id;
            }
        },
        logout: (state) => {
            state.user = null;
            state.isAuthenticated = false;
            state.isLoading = false;
            state.selectedTenantId = null;
        },
        setLoading: (state, action: PayloadAction<boolean>) => {
            state.isLoading = action.payload;
        },
        setSelectedTenant: (state, action: PayloadAction<number | null>) => {
            state.selectedTenantId = action.payload;
        },
    },
});

export const { setUser, logout, setLoading, setSelectedTenant } = authSlice.actions;
export default authSlice.reducer;

// Selectors
export const selectUser = (state: { auth: AuthState }) => state.auth.user;
export const selectIsAuthenticated = (state: { auth: AuthState }) => state.auth.isAuthenticated;
export const selectIsLoading = (state: { auth: AuthState }) => state.auth.isLoading;
export const selectIsSuperAdmin = (state: { auth: AuthState }) => state.auth.user?.is_super_admin ?? false;
export const selectSelectedTenantId = (state: { auth: AuthState }) => state.auth.selectedTenantId;
export const selectTenantName = (state: { auth: AuthState }) => state.auth.user?.tenant?.name ?? null;
