import { Navigate, Outlet } from 'react-router-dom';
import { useAppSelector } from '@/app/store';
import { selectIsSuperAdmin } from '../authSlice';

export function RequireSuperAdmin() {
    const isSuperAdmin = useAppSelector(selectIsSuperAdmin);

    if (!isSuperAdmin) {
        return <Navigate to="/" replace />;
    }

    return <Outlet />;
}
