import { Routes, Route, Navigate } from 'react-router-dom';
import { LoginPage, RequireAuth } from '@/features/auth';
import { AppLayout } from '@/components/layout/AppLayout';


// Temporary placeholder pages
function DashboardPage() {
    return (
        <div className="p-8">
            <h1 className="text-3xl font-bold text-white">Дашборд</h1>
            <p className="text-slate-400 mt-2">Добро пожаловать в административную панель</p>
        </div>
    );
}

export function AppRoutes() {
    return (
        <Routes>
            {/* Public */}
            <Route path="/login" element={<LoginPage />} />

            {/* Protected */}
            <Route element={<RequireAuth />}>
                <Route element={<AppLayout />}>
                    <Route path="/" element={<DashboardPage />} />
                    <Route path="/documents" element={<div className="text-white">Documents</div>} />
                    <Route path="/chat-history" element={<div className="text-white">Chat History</div>} />
                    <Route path="/organizations" element={<div className="text-white">Organizations</div>} />
                    <Route path="/users" element={<div className="text-white">Users</div>} />
                    <Route path="/integrations/telegram" element={<div className="text-white">Telegram</div>} />
                    <Route path="/integrations/llm" element={<div className="text-white">LLM</div>} />
                    <Route path="/access/roles" element={<div className="text-white">Roles</div>} />
                    <Route path="/access/permissions" element={<div className="text-white">Permissions</div>} />
                </Route>
            </Route>

            {/* Fallback */}
            <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
    );
}
