import { Routes, Route, Navigate } from 'react-router-dom';
import { LoginPage, RequireAuth, RequireSuperAdmin } from '@/features/auth';
import { AppLayout } from '@/components/layout/AppLayout';
import { DashboardPage } from '@/features/dashboard';
import { OrganizationsPage } from '@/features/organizations';
import { UsersPage } from '@/features/users';
import { DocumentsPage } from '@/features/documents';
import { ChatHistoryPage } from '@/features/chat-history';
import { TelegramBotsPage, LlmModelsPage, DemoSettingsPage } from '@/features/integrations';
import { RolesPage } from '@/features/access-control';

export function AppRoutes() {
  return (
    <Routes>
      {/* Public */}
      <Route path="/auth" element={<LoginPage />} />

      {/* Protected */}
      <Route element={<RequireAuth />}>
        <Route element={<AppLayout />}>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/documents" element={<DocumentsPage />} />
          <Route path="/chat-history" element={<ChatHistoryPage />} />
          <Route
            path="/organizations"
            element={
              <RequireSuperAdmin>
                <OrganizationsPage />
              </RequireSuperAdmin>
            }
          />
          <Route path="/users" element={<UsersPage />} />
          <Route path="/integrations/telegram" element={<TelegramBotsPage />} />
          <Route
            path="/integrations/llm"
            element={
              <RequireSuperAdmin>
                <LlmModelsPage />
              </RequireSuperAdmin>
            }
          />
          <Route
            path="/integrations/demo"
            element={
              <RequireSuperAdmin>
                <DemoSettingsPage />
              </RequireSuperAdmin>
            }
          />
          <Route path="/access/roles" element={<RolesPage />} />
        </Route>
      </Route>

      {/* Fallback */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
