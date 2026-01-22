import { Navigate, Outlet } from 'react-router-dom';
import { useAppSelector } from '@/app/store';
import { selectIsSuperAdmin } from '../authSlice';

interface RequireSuperAdminProps {
    children?: React.ReactNode;
}

export function RequireSuperAdmin({ children }: RequireSuperAdminProps) {
    const isSuperAdmin = useAppSelector(selectIsSuperAdmin);

    if (!isSuperAdmin) {
        return <Navigate to="/" replace />;
    }

    // Если передан children — рендерим его, иначе используем Outlet
    return children ? <>{children}</> : <Outlet />;
}
