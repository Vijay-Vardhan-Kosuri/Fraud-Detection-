import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { ShieldOff } from 'lucide-react';
import { AuthProvider, useAuth } from './context/AuthContext';
import { Layout } from './components/Layout';
import { LoadingState } from './components/UI';
import { LoginPage } from './pages/LoginPage';
import { DashboardPage } from './pages/DashboardPage';
import { TransactionsPage } from './pages/TransactionsPage';
import { ImportTransactionsPage } from './pages/ImportTransactionsPage';
import { CustomersPage } from './pages/CustomersPage';
import { AlertsPage } from './pages/AlertsPage';
import { RulesPage } from './pages/RulesPage';
import { RiskAnalysisPage } from './pages/RiskAnalysisPage';
import { InvestigationsPage } from './pages/InvestigationsPage';
import { DataSciencePage } from './pages/DataSciencePage';
import { CompliancePage } from './pages/CompliancePage';
import { ReportsPage } from './pages/ReportsPage';
import { ProfilePage } from './pages/ProfilePage';
import {
  AuditLogsPage,
  InstitutionsPage,
  RolesPage,
  SystemSettingsPage,
  UsersPage,
} from './pages/AdminPages';

const ProtectedRoute: React.FC<{ perm?: string | string[]; children: React.ReactNode }> = ({
  perm,
  children,
}) => {
  const { user, loading, hasPermission } = useAuth();
  if (loading) return <LoadingState message="Verifying security session..." />;
  if (!user) return <Navigate to="/login" replace />;
  if (perm && !hasPermission(perm)) {
    return (
      <div className="bg-white border border-red-200 rounded-lg p-10 text-center max-w-lg mx-auto mt-10">
        <ShieldOff className="w-10 h-10 text-red-600 mx-auto mb-3" />
        <h2 className="text-base font-semibold text-slate-900">Access Restricted by RBAC Policy</h2>
        <p className="text-xs text-slate-600 mt-1">
          Your role ({user.primary_role.replace(/_/g, ' ')}) does not hold the required permissions for this module.
        </p>
      </div>
    );
  }
  return <>{children}</>;
};

const PublicOnlyLogin: React.FC = () => {
  const { user, loading } = useAuth();
  if (loading) return <LoadingState />;
  if (user) return <Navigate to="/dashboard" replace />;
  return <LoginPage />;
};

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<PublicOnlyLogin />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            <Route index element={<Navigate to="/dashboard" replace />} />
            <Route path="dashboard" element={<DashboardPage />} />
            <Route path="profile" element={<ProfilePage />} />

            {/* Transactions */}
            <Route path="transactions" element={<ProtectedRoute perm="transactions.view"><TransactionsPage /></ProtectedRoute>} />
            <Route path="transactions/import" element={<ProtectedRoute perm="transactions.import"><ImportTransactionsPage /></ProtectedRoute>} />
            <Route path="customers" element={<ProtectedRoute perm="customers.view"><CustomersPage /></ProtectedRoute>} />
            <Route path="customers/behavior" element={<ProtectedRoute perm="customers.view"><CustomersPage initialBehaviorMode /></ProtectedRoute>} />

            {/* Fraud Monitoring */}
            <Route path="alerts" element={<ProtectedRoute perm="alerts.view"><AlertsPage /></ProtectedRoute>} />
            <Route path="detection/rules" element={<ProtectedRoute perm="rules.view"><RulesPage /></ProtectedRoute>} />
            <Route path="detection/risk-analysis" element={<ProtectedRoute perm="transactions.view"><RiskAnalysisPage /></ProtectedRoute>} />

            {/* Investigations */}
            <Route path="investigations" element={<ProtectedRoute perm="investigations.view"><InvestigationsPage viewMode="all" /></ProtectedRoute>} />
            <Route path="investigations/assigned" element={<ProtectedRoute perm="investigations.view"><InvestigationsPage viewMode="assigned" /></ProtectedRoute>} />
            <Route path="investigations/escalated" element={<ProtectedRoute perm="investigations.view"><InvestigationsPage viewMode="escalated" /></ProtectedRoute>} />
            <Route path="investigations/history" element={<ProtectedRoute perm="investigations.view"><InvestigationsPage viewMode="history" /></ProtectedRoute>} />

            {/* Data Science */}
            <Route path="data-science/analytics" element={<ProtectedRoute perm="models.view"><DataSciencePage tab="analytics" /></ProtectedRoute>} />
            <Route path="data-science/comparison" element={<ProtectedRoute perm="models.view"><DataSciencePage tab="comparison" /></ProtectedRoute>} />
            <Route path="data-science/configuration" element={<ProtectedRoute perm="models.configure"><DataSciencePage tab="configuration" /></ProtectedRoute>} />
            <Route path="data-science/training-history" element={<ProtectedRoute perm="models.view"><DataSciencePage tab="history" /></ProtectedRoute>} />

            {/* Compliance */}
            <Route path="compliance" element={<ProtectedRoute perm="compliance.view"><CompliancePage /></ProtectedRoute>} />
            <Route path="compliance/reports" element={<ProtectedRoute perm="compliance.view"><CompliancePage reportsView /></ProtectedRoute>} />

            {/* Reporting */}
            <Route path="reports" element={<ProtectedRoute perm="reports.view"><ReportsPage /></ProtectedRoute>} />
            <Route path="reports/export" element={<ProtectedRoute perm="reports.export"><ReportsPage /></ProtectedRoute>} />

            {/* Administration */}
            <Route path="admin/users" element={<ProtectedRoute perm={['users.manage_all', 'users.manage_institution', 'users.view']}><UsersPage /></ProtectedRoute>} />
            <Route path="admin/roles" element={<ProtectedRoute perm="roles.manage"><RolesPage /></ProtectedRoute>} />
            <Route path="admin/institutions" element={<ProtectedRoute perm={['institutions.manage', 'institutions.view']}><InstitutionsPage /></ProtectedRoute>} />
            <Route path="admin/audit-logs" element={<ProtectedRoute perm="audit.view"><AuditLogsPage /></ProtectedRoute>} />
            <Route path="admin/settings" element={<ProtectedRoute perm="platform.manage_settings"><SystemSettingsPage /></ProtectedRoute>} />
          </Route>
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;

// All application routes protected via RBAC ProtectedRoute guard
