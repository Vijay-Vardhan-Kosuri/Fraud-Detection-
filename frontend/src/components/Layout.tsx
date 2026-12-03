import React, { useEffect, useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  ArrowLeftRight,
  BarChart3,
  Bell,
  Briefcase,
  Building2,
  CheckCheck,
  ChevronDown,
  Cpu,
  FileBarChart2,
  FileCheck2,
  FileSpreadsheet,
  GitCompare,
  History,
  KeyRound,
  LayoutDashboard,
  LogOut,
  Menu,
  Scale,
  Settings,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  Upload,
  UserCheck,
  Users,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api } from '../lib/api';
import { NotificationItem } from '../types';

interface NavItem {
  label: string;
  to: string;
  icon: React.ReactNode;
  perm?: string | string[];
}

interface NavGroup {
  title: string;
  items: NavItem[];
}

export const Layout: React.FC = () => {
  const { user, logout, hasPermission } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const loadNotifications = async () => {
    try {
      const [listRes, countRes] = await Promise.all([
        api.get('/notifications/?page_size=8'),
        api.get('/notifications/unread_count/'),
      ]);
      setNotifications(listRes.data.results || []);
      setUnreadCount(countRes.data.unread_count || 0);
    } catch {
      // ignore transient polling errors
    }
  };

  useEffect(() => {
    loadNotifications();
    const timer = setInterval(loadNotifications, 30000);
    return () => clearInterval(timer);
  }, []);

  const markRead = async (id: string, link?: string) => {
    await api.post(`/notifications/${id}/mark_read/`);
    await loadNotifications();
    setNotifOpen(false);
    if (link) navigate(link);
  };

  const markAllRead = async () => {
    await api.post('/notifications/mark_all_read/');
    await loadNotifications();
  };

  const navGroups: NavGroup[] = [
    {
      title: 'Overview',
      items: [{ label: 'Dashboard', to: '/dashboard', icon: <LayoutDashboard className="w-4 h-4" /> }],
    },
    {
      title: 'Transaction Management',
      items: [
        { label: 'All Transactions', to: '/transactions', icon: <ArrowLeftRight className="w-4 h-4" />, perm: 'transactions.view' },
        { label: 'Import Transactions', to: '/transactions/import', icon: <Upload className="w-4 h-4" />, perm: 'transactions.import' },
        { label: 'Customer Profiles', to: '/customers', icon: <Users className="w-4 h-4" />, perm: 'customers.view' },
      ],
    },
    {
      title: 'Fraud Monitoring',
      items: [
        { label: 'Fraud Alerts', to: '/alerts', icon: <AlertTriangle className="w-4 h-4" />, perm: 'alerts.view' },
        { label: 'Detection Rules', to: '/detection/rules', icon: <ShieldAlert className="w-4 h-4" />, perm: 'rules.view' },
        { label: 'Risk Analysis', to: '/detection/risk-analysis', icon: <Activity className="w-4 h-4" />, perm: 'transactions.view' },
        { label: 'Customer Behavior', to: '/customers/behavior', icon: <UserCheck className="w-4 h-4" />, perm: 'customers.view' },
      ],
    },
    {
      title: 'Investigations',
      items: [
        { label: 'Investigation Cases', to: '/investigations', icon: <Briefcase className="w-4 h-4" />, perm: 'investigations.view' },
        { label: 'Assigned Cases', to: '/investigations/assigned', icon: <FileCheck2 className="w-4 h-4" />, perm: 'investigations.view' },
        { label: 'Escalated Cases', to: '/investigations/escalated', icon: <Scale className="w-4 h-4" />, perm: 'investigations.view' },
        { label: 'Investigation History', to: '/investigations/history', icon: <History className="w-4 h-4" />, perm: 'investigations.view' },
      ],
    },
    {
      title: 'Data Science',
      items: [
        { label: 'Model Analytics', to: '/data-science/analytics', icon: <BarChart3 className="w-4 h-4" />, perm: 'models.view' },
        { label: 'Model Comparison', to: '/data-science/comparison', icon: <GitCompare className="w-4 h-4" />, perm: 'models.view' },
        { label: 'Model Configuration', to: '/data-science/configuration', icon: <Sliders className="w-4 h-4" />, perm: 'models.configure' },
        { label: 'Training History', to: '/data-science/training-history', icon: <Cpu className="w-4 h-4" />, perm: 'models.view' },
      ],
    },
    {
      title: 'Compliance',
      items: [
        { label: 'Compliance Reviews', to: '/compliance', icon: <ShieldCheck className="w-4 h-4" />, perm: 'compliance.view' },
        { label: 'Compliance Reports', to: '/compliance/reports', icon: <FileBarChart2 className="w-4 h-4" />, perm: 'compliance.view' },
      ],
    },
    {
      title: 'Reporting',
      items: [
        { label: 'Analytics Reports', to: '/reports', icon: <FileSpreadsheet className="w-4 h-4" />, perm: 'reports.view' },
        { label: 'Export Center', to: '/reports/export', icon: <FileBarChart2 className="w-4 h-4" />, perm: 'reports.export' },
      ],
    },
    {
      title: 'Administration',
      items: [
        { label: 'User Management', to: '/admin/users', icon: <Users className="w-4 h-4" />, perm: ['users.manage_all', 'users.manage_institution', 'users.view'] },
        { label: 'Role Management', to: '/admin/roles', icon: <KeyRound className="w-4 h-4" />, perm: 'roles.manage' },
        { label: 'Institution Management', to: '/admin/institutions', icon: <Building2 className="w-4 h-4" />, perm: ['institutions.manage', 'institutions.view'] },
        { label: 'Audit Logs', to: '/admin/audit-logs', icon: <History className="w-4 h-4" />, perm: 'audit.view' },
        { label: 'System Settings', to: '/admin/settings', icon: <Settings className="w-4 h-4" />, perm: 'platform.manage_settings' },
      ],
    },
  ];

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const renderSidebarContent = () => (
    <div className="flex flex-col h-full bg-white border-r border-slate-200">
      {/* Brand Lockup */}
      <div className="h-16 px-5 flex items-center justify-between border-b border-slate-200 shrink-0">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-md bg-[#012371] flex items-center justify-center text-white">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
              <path d="M12 2L4 5v6.09c0 5.05 3.41 9.76 8 10.91 4.59-1.15 8-5.86 8-10.91V5l-8-3z" />
              <path d="M9 12l2 2 4-4" />
            </svg>
          </div>
          <div>
            <span className="font-display font-bold text-base tracking-tight text-[#14161D]">
              Fraud<span className="text-[#084AF3]">Guard</span>
            </span>
            <p className="text-[10px] uppercase tracking-widest text-slate-400 font-medium leading-none mt-0.5">
              AML &amp; Risk Suite
            </p>
          </div>
        </div>
        <button className="lg:hidden p-1 text-slate-500" onClick={() => setSidebarOpen(false)}>
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-5">
        {navGroups.map((group) => {
          const visibleItems = group.items.filter((item) => !item.perm || hasPermission(item.perm));
          if (visibleItems.length === 0) return null;
          return (
            <div key={group.title}>
              <p className="px-3 mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                {group.title}
              </p>
              <div className="space-y-0.5">
                {visibleItems.map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.to === '/transactions' || item.to === '/investigations' || item.to === '/customers' || item.to === '/reports' || item.to === '/compliance'}
                    onClick={() => setSidebarOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-2.5 px-3 py-2 rounded-md text-[13px] font-medium transition-colors ${
                        isActive
                          ? 'bg-[#EEF4FF] text-[#084AF3] border-l-2 border-[#084AF3]'
                          : 'text-slate-600 hover:bg-slate-100/80 hover:text-slate-900'
                      }`
                    }
                  >
                    {item.icon}
                    <span>{item.label}</span>
                  </NavLink>
                ))}
              </div>
            </div>
          );
        })}
      </nav>

      {/* Role Footer */}
      <div className="p-3.5 border-t border-slate-200 bg-slate-50/70">
        <div className="text-[11px] text-slate-500 font-medium">Active Security Role</div>
        <div className="text-xs font-semibold text-[#012371] mt-0.5">
          {user?.primary_role.replace(/_/g, ' ')}
        </div>
        <div className="text-[11px] text-slate-500 truncate mt-0.5">
          {user?.institution_name || 'All Institutions (Platform)'}
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#F6F7F8]">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen">
        {renderSidebarContent()}
      </aside>

      {/* Mobile Drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="w-64 h-full">{renderSidebarContent()}</div>
          <div className="flex-1 bg-slate-900/40" onClick={() => setSidebarOpen(false)} />
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Bar */}
        <header className="h-16 bg-white border-b border-slate-200 px-4 sm:px-6 flex items-center justify-between sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-md text-slate-600 hover:bg-slate-100"
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="hidden sm:flex items-center gap-2 text-xs">
              <span className="px-2.5 py-1 rounded bg-slate-100 text-slate-700 font-medium border border-slate-200">
                {user?.institution_name || 'Global Platform Authority'}
              </span>
              <span className="px-2 py-1 rounded bg-amber-50 text-amber-800 border border-amber-200 font-medium">
                Synthetic Demo Data Tagged
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {/* Notifications */}
            <div className="relative">
              <button
                onClick={() => {
                  setNotifOpen(!notifOpen);
                  setProfileOpen(false);
                }}
                className="relative p-2 rounded-md text-slate-600 hover:bg-slate-100 border border-transparent hover:border-slate-200"
                aria-label="Notifications"
              >
                <Bell className="w-4 h-4" />
                {unreadCount > 0 && (
                  <span className="absolute -top-0.5 -right-0.5 min-w-[18px] h-[18px] px-1 rounded-full bg-[#084AF3] text-white text-[10px] font-semibold flex items-center justify-center tabular-nums">
                    {unreadCount}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 sm:w-96 bg-white border border-slate-200 rounded-lg shadow-elevated z-50">
                  <div className="px-4 py-2.5 border-b border-slate-200 flex items-center justify-between">
                    <span className="text-xs font-semibold text-slate-800">Notifications</span>
                    <button
                      onClick={markAllRead}
                      className="inline-flex items-center gap-1 text-[11px] text-[#084AF3] hover:underline font-medium"
                    >
                      <CheckCheck className="w-3.5 h-3.5" /> Mark all read
                    </button>
                  </div>
                  <div className="max-h-80 overflow-y-auto divide-y divide-slate-100">
                    {notifications.length === 0 ? (
                      <p className="py-8 text-center text-xs text-slate-500">No notifications yet.</p>
                    ) : (
                      notifications.map((n) => (
                        <button
                          key={n.id}
                          onClick={() => markRead(n.id, n.link)}
                          className={`w-full text-left px-4 py-3 hover:bg-slate-50 transition-colors ${
                            !n.is_read ? 'bg-[#EEF4FF]/40' : ''
                          }`}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-semibold text-slate-800 truncate">{n.title}</span>
                            {!n.is_read && <span className="w-2 h-2 rounded-full bg-[#084AF3] shrink-0" />}
                          </div>
                          <p className="text-[11px] text-slate-600 mt-0.5 line-clamp-2">{n.message}</p>
                        </button>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* User Profile */}
            <div className="relative">
              <button
                onClick={() => {
                  setProfileOpen(!profileOpen);
                  setNotifOpen(false);
                }}
                className="flex items-center gap-2.5 pl-2 pr-2.5 py-1.5 rounded-md border border-slate-200 hover:bg-slate-50"
              >
                <div className="w-7 h-7 rounded bg-[#012371] text-white text-xs font-semibold flex items-center justify-center">
                  {user?.full_name?.slice(0, 2).toUpperCase() || 'FG'}
                </div>
                <div className="hidden md:block text-left">
                  <div className="text-xs font-semibold text-slate-800 leading-tight">{user?.full_name}</div>
                  <div className="text-[10px] text-slate-500 leading-tight">{user?.email}</div>
                </div>
                <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
              </button>

              {profileOpen && (
                <div className="absolute right-0 mt-2 w-52 bg-white border border-slate-200 rounded-lg shadow-elevated py-1 z-50">
                  <button
                    onClick={() => {
                      setProfileOpen(false);
                      navigate('/profile');
                    }}
                    className="w-full text-left px-4 py-2 text-xs text-slate-700 hover:bg-slate-50 flex items-center gap-2"
                  >
                    <Settings className="w-3.5 h-3.5" /> Profile &amp; Security
                  </button>
                  <button
                    onClick={handleLogout}
                    className="w-full text-left px-4 py-2 text-xs text-red-600 hover:bg-red-50 flex items-center gap-2 border-t border-slate-100"
                  >
                    <LogOut className="w-3.5 h-3.5" /> Sign Out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Page Body */}
        <main className="flex-1 p-4 sm:p-6 max-w-[1600px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
};

// Responsive mobile sidebar drawer + sticky top navigation bar
