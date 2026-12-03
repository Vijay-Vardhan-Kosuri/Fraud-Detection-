import React, { useState } from 'react';
import { CheckCircle2, Lock, UserCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api, getErrorMessage } from '../lib/api';
import { PageHeader, StatusPill } from '../components/UI';

export const ProfilePage: React.FC = () => {
  const { user, refreshProfile } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [department, setDepartment] = useState(user?.department || '');
  const [phone, setPhone] = useState(user?.phone || '');
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg('');
    setErr('');
    try {
      await api.patch('/auth/me/', { full_name: fullName, department, phone });
      await refreshProfile();
      setMsg('Profile details updated.');
    } catch (error) {
      setErr(getErrorMessage(error));
    }
  };

  const changePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg('');
    setErr('');
    try {
      const res = await api.post('/auth/change-password/', {
        current_password: currentPassword,
        new_password: newPassword,
      });
      setCurrentPassword('');
      setNewPassword('');
      setMsg(res.data.detail);
    } catch (error) {
      setErr(getErrorMessage(error));
    }
  };

  return (
    <div>
      <PageHeader title="Profile & Security Settings" description="Manage your personal credentials and inspect assigned RBAC permissions." />

      {msg && (
        <div className="mb-4 p-3 rounded-md bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4" /> {msg}
        </div>
      )}
      {err && <div className="mb-4 p-3 rounded-md bg-red-50 border border-red-200 text-red-700 text-xs">{err}</div>}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <form onSubmit={saveProfile} className="bg-white border border-slate-200 rounded-lg p-5 shadow-card space-y-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-800 border-b border-slate-100 pb-3">
            <UserCheck className="w-4 h-4 text-[#084AF3]" /> Account Identity
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Email</label>
            <input disabled value={user?.email || ''} className="w-full px-3 py-2 text-sm bg-slate-50 border border-slate-200 rounded-md text-slate-500" />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Full Name</label>
            <input value={fullName} onChange={(e) => setFullName(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Department</label>
              <input value={department} onChange={(e) => setDepartment(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Phone</label>
              <input value={phone} onChange={(e) => setPhone(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" />
            </div>
          </div>
          <div className="flex items-center justify-between pt-2">
            <StatusPill status={user?.primary_role || ''} />
            <button type="submit" className="px-4 py-2 bg-[#084AF3] hover:bg-[#0F3BAC] text-white text-xs font-medium rounded-md">
              Save Profile
            </button>
          </div>
        </form>

        <form onSubmit={changePassword} className="bg-white border border-slate-200 rounded-lg p-5 shadow-card space-y-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-800 border-b border-slate-100 pb-3">
            <Lock className="w-4 h-4 text-[#084AF3]" /> Change Password
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Current Password</label>
            <input type="password" required value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">New Password</label>
            <input type="password" required value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" />
          </div>
          <button type="submit" className="px-4 py-2 bg-[#012371] hover:bg-[#084AF3] text-white text-xs font-medium rounded-md">
            Update Password
          </button>

          <div className="pt-4 border-t border-slate-100">
            <div className="text-xs font-semibold text-slate-700 mb-2">Effective RBAC Permissions ({user?.effective_permissions?.length || 0})</div>
            <div className="flex flex-wrap gap-1.5 max-h-36 overflow-y-auto">
              {user?.effective_permissions?.map((p) => (
                <span key={p} className="px-2 py-0.5 text-[11px] font-mono bg-slate-100 text-slate-700 rounded border border-slate-200">
                  {p}
                </span>
              ))}
            </div>
          </div>
        </form>
      </div>
    </div>
  );
};

// ProfilePage displays effective RBAC permissions and password change form
