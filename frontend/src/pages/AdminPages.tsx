import React, { useEffect, useState } from 'react';
import { Activity, Building2, KeyRound, Plus, Power, Save, Shield, Users } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api, getErrorMessage } from '../lib/api';
import {
  LoadingState,
  Modal,
  PageHeader,
  Pagination,
  StatusPill,
} from '../components/UI';

export const UsersPage: React.FC = () => {
  const { user, hasPermission } = useAuth();
  const canManageAll = hasPermission('users.manage_all');
  const canManageInst = hasPermission('users.manage_institution');
  const canManage = canManageAll || canManageInst;

  const [users, setUsers] = useState<any[]>([]);
  const [institutions, setInstitutions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [createOpen, setCreateOpen] = useState(false);
  const [error, setError] = useState('');
  const [form, setForm] = useState({
    username: '',
    email: '',
    full_name: '',
    password: 'FraudGuard@2026',
    primary_role: 'FRAUD_ANALYST',
    institution: '',
    department: 'Risk Operations',
  });

  const loadUsers = async () => {
    setLoading(true);
    try {
      const [uRes, iRes] = await Promise.all([
        api.get('/auth/users/?page_size=50'),
        api.get('/institutions/?page_size=50').catch(() => ({ data: { results: [] } })),
      ]);
      setUsers(uRes.data.results || []);
      setInstitutions(iRes.data.results || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadUsers();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await api.post('/auth/users/', {
        ...form,
        institution: canManageAll ? form.institution || null : user?.institution,
      });
      setCreateOpen(false);
      loadUsers();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const toggleActive = async (id: number) => {
    try {
      await api.post(`/auth/users/${id}/toggle_active/`);
      loadUsers();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div>
      <PageHeader
        title="User & Staff Management"
        description="Provision institutional personnel, assign RBAC roles, and control account activation status."
        actions={
          canManage && (
            <button onClick={() => setCreateOpen(true)} className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-[#084AF3] text-white text-xs font-medium rounded-md">
              <Plus className="w-4 h-4" /> Provision User
            </button>
          )
        }
      />
      {error && <div className="mb-4 p-3 rounded bg-red-50 border border-red-200 text-red-700 text-xs">{error}</div>}
      <div className="bg-white border border-slate-200 rounded-lg shadow-card overflow-hidden">
        {loading ? (
          <LoadingState />
        ) : (
          <table className="w-full text-xs">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-slate-600 text-left">
                <th className="px-4 py-3">User</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Institution</th>
                <th className="px-4 py-3">Department</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Last Login IP</th>
                {canManage && <th className="px-4 py-3 text-right">Action</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-4 py-3">
                    <div className="font-semibold text-slate-900">{u.full_name}</div>
                    <div className="text-[11px] text-slate-500">{u.email}</div>
                  </td>
                  <td className="px-4 py-3"><StatusPill status={u.primary_role} /></td>
                  <td className="px-4 py-3 text-slate-700">{u.institution_name || 'Platform Global'}</td>
                  <td className="px-4 py-3 text-slate-600">{u.department || '—'}</td>
                  <td className="px-4 py-3"><StatusPill status={u.is_active ? 'ACTIVE' : 'SUSPENDED'} /></td>
                  <td className="px-4 py-3 font-mono text-slate-500">{u.last_login_ip || '—'}</td>
                  {canManage && (
                    <td className="px-4 py-3 text-right">
                      <button onClick={() => toggleActive(u.id)} className="inline-flex items-center gap-1 px-2.5 py-1 border border-slate-200 rounded hover:bg-slate-50">
                        <Power className="w-3.5 h-3.5" /> {u.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Provision New User Account">
        <form onSubmit={handleCreate} className="space-y-3 text-xs">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block font-medium text-slate-700 mb-1">Full Name</label>
              <input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Username</label>
              <input required value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Work Email</label>
              <input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Temporary Password</label>
              <input type="password" required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Role</label>
              <select value={form.primary_role} onChange={(e) => setForm({ ...form, primary_role: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded">
                {canManageAll && <option value="SUPER_ADMIN">Super Admin</option>}
                {canManageAll && <option value="INSTITUTION_ADMIN">Institution Administrator</option>}
                <option value="FRAUD_ANALYST">Fraud Analyst</option>
                <option value="FRAUD_INVESTIGATION_OFFICER">Fraud Investigation Officer</option>
                <option value="COMPLIANCE_OFFICER">Compliance Officer</option>
                <option value="AUDITOR">Auditor / Read-Only</option>
              </select>
            </div>
            {canManageAll && (
              <div>
                <label className="block font-medium text-slate-700 mb-1">Institution</label>
                <select value={form.institution} onChange={(e) => setForm({ ...form, institution: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded">
                  <option value="">Platform Global (Super Admin)</option>
                  {institutions.map((i) => (
                    <option key={i.id} value={i.id}>{i.name}</option>
                  ))}
                </select>
              </div>
            )}
          </div>
          <div className="flex justify-end gap-2 pt-3">
            <button type="button" onClick={() => setCreateOpen(false)} className="px-3 py-1.5 border border-slate-300 rounded">Cancel</button>
            <button type="submit" className="px-4 py-1.5 bg-[#084AF3] text-white rounded font-medium">Create Account</button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export const RolesPage: React.FC = () => {
  const [roles, setRoles] = useState<any[]>([]);
  const [permissions, setPermissions] = useState<any[]>([]);
  const [selectedRole, setSelectedRole] = useState<any>(null);
  const [checked, setChecked] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState('');

  const load = async () => {
    setLoading(true);
    const [rRes, pRes] = await Promise.all([api.get('/auth/roles/?page_size=20'), api.get('/auth/permissions/')]);
    const list = rRes.data.results || [];
    setRoles(list);
    setPermissions(pRes.data || []);
    if (list.length > 0 && !selectedRole) {
      setSelectedRole(list[0]);
      setChecked((list[0].permissions || []).map((p: any) => p.codename));
    }
    setLoading(false);
  };

  useEffect(() => {
    load();
  }, []);

  const selectRole = (r: any) => {
    setSelectedRole(r);
    setChecked((r.permissions || []).map((p: any) => p.codename));
    setMsg('');
  };

  const togglePerm = (code: string) => {
    setChecked((prev) => (prev.includes(code) ? prev.filter((c) => c !== code) : [...prev, code]));
  };

  const savePermissions = async () => {
    if (!selectedRole) return;
    await api.post(`/auth/roles/${selectedRole.id}/update_permissions/`, { permission_codenames: checked });
    setMsg(`Updated permissions for ${selectedRole.name}.`);
    load();
  };

  if (loading) return <LoadingState />;

  return (
    <div>
      <PageHeader title="Role & Granular Permission Matrix" description="Configure fine-grained RBAC permissions across platform roles with audit tracking." />
      {msg && <div className="mb-4 p-3 rounded bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs">{msg}</div>}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-4 bg-white border border-slate-200 rounded-lg shadow-card divide-y divide-slate-100">
          {roles.map((r) => (
            <button
              key={r.id}
              onClick={() => selectRole(r)}
              className={`w-full text-left px-4 py-3 hover:bg-slate-50 ${selectedRole?.id === r.id ? 'bg-[#EEF4FF] border-l-2 border-[#084AF3]' : ''}`}
            >
              <div className="text-xs font-semibold text-slate-900 flex items-center gap-2"><KeyRound className="w-3.5 h-3.5 text-[#084AF3]" /> {r.name}</div>
              <div className="text-[11px] font-mono text-slate-500 mt-0.5">{r.code} • {r.permissions?.length || 0} permissions</div>
            </button>
          ))}
        </div>
        <div className="lg:col-span-8 bg-white border border-slate-200 rounded-lg p-5 shadow-card">
          {selectedRole && (
            <>
              <div className="flex items-center justify-between pb-3 border-b border-slate-200 mb-4">
                <div>
                  <h3 className="text-sm font-semibold text-slate-900">{selectedRole.name}</h3>
                  <p className="text-xs text-slate-500">{selectedRole.description}</p>
                </div>
                <button onClick={savePermissions} className="inline-flex items-center gap-1.5 px-3.5 py-1.5 bg-[#084AF3] text-white text-xs font-medium rounded-md">
                  <Save className="w-3.5 h-3.5" /> Save Permissions
                </button>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-xs">
                {permissions.map((p) => (
                  <label key={p.id} className="flex items-start gap-2.5 p-2.5 rounded border border-slate-200 hover:bg-slate-50 cursor-pointer">
                    <input type="checkbox" checked={checked.includes(p.codename)} onChange={() => togglePerm(p.codename)} className="mt-0.5" />
                    <div>
                      <div className="font-mono font-semibold text-slate-800">{p.codename}</div>
                      <div className="text-[11px] text-slate-500">{p.description}</div>
                    </div>
                  </label>
                ))}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export const InstitutionsPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const canManage = hasPermission('institutions.manage');
  const [institutions, setInstitutions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [createOpen, setCreateOpen] = useState(false);
  const [error, setError] = useState('');
  const [form, setForm] = useState({
    name: '',
    code: '',
    institution_type: 'BANK',
    country: 'India',
    regulatory_license: '',
    contact_email: '',
    default_currency: 'INR',
  });

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.get('/institutions/?page_size=50');
      setInstitutions(res.data.results || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await api.post('/institutions/', form);
      setCreateOpen(false);
      load();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div>
      <PageHeader
        title="Financial Institutions Registry"
        description="Tenant-isolated banks, fintechs, and PSPs registered on FraudGuard."
        actions={
          canManage && (
            <button onClick={() => setCreateOpen(true)} className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-[#084AF3] text-white text-xs font-medium rounded-md">
              <Plus className="w-4 h-4" /> Register Institution
            </button>
          )
        }
      />
      {error && <div className="mb-4 p-3 rounded bg-red-50 border border-red-200 text-red-700 text-xs">{error}</div>}
      {loading ? (
        <LoadingState />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {institutions.map((inst) => (
            <div key={inst.id} className="bg-white border border-slate-200 rounded-lg p-5 shadow-card text-xs space-y-3">
              <div className="flex items-start justify-between">
                <div>
                  <div className="font-semibold text-sm text-[#14161D] flex items-center gap-1.5">
                    <Building2 className="w-4 h-4 text-[#084AF3]" /> {inst.name}
                  </div>
                  <div className="font-mono text-[11px] text-slate-500 mt-0.5">{inst.code} • {inst.institution_type}</div>
                </div>
                <StatusPill status={inst.status} />
              </div>
              <div className="text-slate-600">License: {inst.regulatory_license || '—'} • {inst.country}</div>
              <div className="grid grid-cols-3 gap-2 pt-2 border-t border-slate-100 text-center">
                <div><div className="text-slate-400">Users</div><div className="font-mono font-bold text-slate-900">{inst.user_count}</div></div>
                <div><div className="text-slate-400">Transactions</div><div className="font-mono font-bold text-slate-900">{inst.transaction_count}</div></div>
                <div><div className="text-slate-400">High/Crit</div><div className="font-mono font-bold text-red-600">{inst.suspicious_count}</div></div>
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Register Financial Institution">
        <form onSubmit={handleCreate} className="space-y-3 text-xs">
          <div className="grid grid-cols-2 gap-3">
            <div><label className="block font-medium mb-1">Institution Name</label><input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded" /></div>
            <div><label className="block font-medium mb-1">Institution Code</label><input required value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value.toUpperCase() })} placeholder="e.g. METROBANK" className="w-full px-3 py-1.5 border border-slate-300 rounded font-mono" /></div>
            <div>
              <label className="block font-medium mb-1">Type</label>
              <select value={form.institution_type} onChange={(e) => setForm({ ...form, institution_type: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded">
                <option value="BANK">Commercial Bank</option>
                <option value="FINTECH">Fintech</option>
                <option value="PSP">Payment Service Provider</option>
                <option value="NBFC">NBFC</option>
              </select>
            </div>
            <div><label className="block font-medium mb-1">Contact Email</label><input type="email" required value={form.contact_email} onChange={(e) => setForm({ ...form, contact_email: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded" /></div>
            <div><label className="block font-medium mb-1">Regulatory License</label><input value={form.regulatory_license} onChange={(e) => setForm({ ...form, regulatory_license: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded" /></div>
            <div><label className="block font-medium mb-1">Country</label><input value={form.country} onChange={(e) => setForm({ ...form, country: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded" /></div>
          </div>
          <div className="flex justify-end gap-2 pt-3">
            <button type="button" onClick={() => setCreateOpen(false)} className="px-3 py-1.5 border border-slate-300 rounded">Cancel</button>
            <button type="submit" className="px-4 py-1.5 bg-[#084AF3] text-white rounded font-medium">Create Institution</button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export const AuditLogsPage: React.FC = () => {
  const [logs, setLogs] = useState<any[]>([]);
  const [logins, setLogins] = useState<any[]>([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [tab, setTab] = useState<'audit' | 'logins'>('audit');
  const [loading, setLoading] = useState(true);

  const load = async (p = page) => {
    setLoading(true);
    if (tab === 'audit') {
      const res = await api.get('/audit/logs/', { params: { page: p } });
      setLogs(res.data.results || []);
      setCount(res.data.count || 0);
    } else {
      const res = await api.get('/auth/login-history/', { params: { page: p } });
      setLogins(res.data.results || []);
      setCount(res.data.count || 0);
    }
    setLoading(false);
  };

  useEffect(() => {
    load(1);
  }, [tab]);

  return (
    <div>
      <PageHeader
        title="Immutable Audit Logs & Security Monitoring"
        description="Tamper-protected operational ledger of authentications, RBAC edits, imports, rule updates, and investigation decisions."
        actions={
          <div className="flex gap-1 bg-white border border-slate-200 p-0.5 rounded-md text-xs">
            <button onClick={() => setTab('audit')} className={`px-3 py-1.5 rounded ${tab === 'audit' ? 'bg-[#012371] text-white font-medium' : 'text-slate-600'}`}>
              Audit Trail
            </button>
            <button onClick={() => setTab('logins')} className={`px-3 py-1.5 rounded ${tab === 'logins' ? 'bg-[#012371] text-white font-medium' : 'text-slate-600'}`}>
              Login &amp; Security Events
            </button>
          </div>
        }
      />
      <div className="bg-white border border-slate-200 rounded-lg shadow-card overflow-hidden">
        {loading ? (
          <LoadingState />
        ) : tab === 'audit' ? (
          <table className="w-full text-xs">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-slate-600 text-left">
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Actor</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Resource</th>
                <th className="px-4 py-3">IP Address</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {logs.map((l) => (
                <tr key={l.id}>
                  <td className="px-4 py-2.5 text-slate-500 tabular-nums">{new Date(l.created_at).toLocaleString()}</td>
                  <td className="px-4 py-2.5 font-medium text-slate-800">{l.actor_email || 'System'}</td>
                  <td className="px-4 py-2.5 text-slate-500">{l.actor_role || '—'}</td>
                  <td className="px-4 py-2.5 font-mono font-semibold text-slate-900">{l.action}</td>
                  <td className="px-4 py-2.5 text-slate-700">{l.resource}</td>
                  <td className="px-4 py-2.5 font-mono text-slate-500">{l.ip_address || '—'}</td>
                  <td className="px-4 py-2.5"><StatusPill status={l.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <table className="w-full text-xs">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-slate-600 text-left">
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Email Attempted</th>
                <th className="px-4 py-3">User / Role</th>
                <th className="px-4 py-3">Outcome</th>
                <th className="px-4 py-3">Reason</th>
                <th className="px-4 py-3">IP Address</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {logins.map((l) => (
                <tr key={l.id}>
                  <td className="px-4 py-2.5 text-slate-500 tabular-nums">{new Date(l.created_at).toLocaleString()}</td>
                  <td className="px-4 py-2.5 font-medium text-slate-800">{l.email_attempted}</td>
                  <td className="px-4 py-2.5 text-slate-600">{l.user_name || '—'} ({l.user_role || 'N/A'})</td>
                  <td className="px-4 py-2.5"><StatusPill status={l.success ? 'SUCCESS' : 'FAILED'} /></td>
                  <td className="px-4 py-2.5 text-slate-600">{l.failure_reason || 'Authenticated'}</td>
                  <td className="px-4 py-2.5 font-mono text-slate-500">{l.ip_address || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <Pagination page={page} totalCount={count} onPageChange={(p) => { setPage(p); load(p); }} />
      </div>
    </div>
  );
};

export const SystemSettingsPage: React.FC = () => {
  const [health, setHealth] = useState<any>(null);
  const [settings, setSettings] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState('');

  const load = async () => {
    setLoading(true);
    const [hRes, sRes] = await Promise.all([api.get('/analytics/system-health/'), api.get('/analytics/system-settings/')]);
    setHealth(hRes.data);
    setSettings(sRes.data || []);
    setLoading(false);
  };

  useEffect(() => {
    load();
  }, []);

  const updateSetting = async (item: any, newValStr: string) => {
    try {
      const parsed = JSON.parse(newValStr);
      await api.patch('/analytics/system-settings/', { key: item.key, value: parsed, description: item.description });
      setMsg(`Updated ${item.key}.`);
      load();
    } catch {
      setMsg('Invalid JSON payload for setting value.');
    }
  };

  if (loading) return <LoadingState />;

  return (
    <div>
      <PageHeader title="Platform System Settings & Health" description="Monitor MySQL database connectivity, ML engine status, data retention, and global configuration." />
      {msg && <div className="mb-4 p-3 rounded bg-blue-50 border border-blue-200 text-[#012371] text-xs">{msg}</div>}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6 text-xs">
        <div className="bg-white border border-slate-200 rounded-lg p-4 shadow-card">
          <div className="flex items-center justify-between"><span className="font-semibold text-slate-700">Application Health</span><StatusPill status={health?.status} /></div>
          <div className="mt-2 text-slate-600">Database: <strong>{health?.database?.engine}</strong> ({health?.database?.connected ? 'Connected' : 'Error'})</div>
        </div>
        <div className="bg-white border border-slate-200 rounded-lg p-4 shadow-card">
          <div className="font-semibold text-slate-700">Security Telemetry</div>
          <div className="mt-2 text-slate-600">Failed Logins: <strong>{health?.security?.total_failed_logins}</strong> • Locked Accounts: <strong>{health?.security?.locked_accounts}</strong></div>
        </div>
        <div className="bg-white border border-slate-200 rounded-lg p-4 shadow-card">
          <div className="font-semibold text-slate-700">Platform Corpus</div>
          <div className="mt-2 text-slate-600">Transactions: <strong>{health?.counts?.transactions}</strong> • Audit Events: <strong>{health?.counts?.audit_logs}</strong></div>
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-card space-y-4 text-xs">
        <h3 className="text-sm font-semibold text-[#14161D]">Global Platform Settings</h3>
        {settings.map((s) => (
          <SettingRow key={s.id} item={s} onSave={updateSetting} />
        ))}
      </div>
    </div>
  );
};

const SettingRow: React.FC<{ item: any; onSave: (item: any, val: string) => void }> = ({ item, onSave }) => {
  const [val, setVal] = useState(JSON.stringify(item.value));
  return (
    <div className="p-3 rounded border border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
      <div>
        <div className="font-mono font-semibold text-slate-900">{item.key}</div>
        <div className="text-slate-500">{item.description}</div>
      </div>
      <div className="flex items-center gap-2">
        <input value={val} onChange={(e) => setVal(e.target.value)} className="px-2.5 py-1.5 border border-slate-300 rounded font-mono w-64" />
        <button onClick={() => onSave(item, val)} className="px-3 py-1.5 bg-[#084AF3] text-white rounded font-medium">
          Save
        </button>
      </div>
    </div>
  );
};

// Contains UsersPage, RolesPage, InstitutionsPage, AuditLogsPage, and SystemSettingsPage
