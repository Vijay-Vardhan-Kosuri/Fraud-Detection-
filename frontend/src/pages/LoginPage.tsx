import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertCircle, ArrowRight, CheckCircle2, KeyRound, Lock, Mail, ShieldCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api, getErrorMessage } from '../lib/api';

const DEMO_ACCOUNTS = [
  { role: 'Super Admin', email: 'superadmin@fraudguard.io', org: 'Platform Owner' },
  { role: 'Institution Admin', email: 'admin@apexbank.io', org: 'Apex Horizon Bank' },
  { role: 'Fraud Analyst', email: 'analyst@apexbank.io', org: 'Apex Horizon Bank' },
  { role: 'Investigation Officer', email: 'investigator@apexbank.io', org: 'Apex Horizon Bank' },
  { role: 'Compliance Officer', email: 'compliance@apexbank.io', org: 'Apex Horizon Bank' },
  { role: 'Auditor (Read-Only)', email: 'auditor@apexbank.io', org: 'Apex Horizon Bank' },
];

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState<'login' | 'forgot' | 'reset'>('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [resetToken, setResetToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [info, setInfo] = useState('');

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await login(email, password);
      navigate('/dashboard');
    } catch (err) {
      setError(getErrorMessage(err, 'Authentication failed. Check your credentials.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleForgot = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setInfo('');
    setSubmitting(true);
    try {
      const res = await api.post('/auth/forgot-password/', { email });
      setInfo(res.data.detail);
      if (res.data.dev_reset_token) {
        setResetToken(res.data.dev_reset_token);
        setMode('reset');
      }
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setInfo('');
    setSubmitting(true);
    try {
      const res = await api.post('/auth/reset-password/', { token: resetToken, new_password: newPassword });
      setInfo(res.data.detail);
      setMode('login');
      setPassword('');
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F6F7F8] flex flex-col lg:flex-row">
      {/* Left Brand & Compliance Architecture Panel */}
      <div className="lg:w-[44%] bg-[#012371] text-white p-8 sm:p-12 flex flex-col justify-between">
        <div>
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-md bg-white/10 border border-white/20 flex items-center justify-center">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
                <path d="M12 2L4 5v6.09c0 5.05 3.41 9.76 8 10.91 4.59-1.15 8-5.86 8-10.91V5l-8-3z" />
                <path d="M9 12l2 2 4-4" />
              </svg>
            </div>
            <div>
              <div className="font-display font-bold text-xl tracking-tight">FraudGuard</div>
              <div className="text-[11px] uppercase tracking-widest text-blue-200">Enterprise Financial Risk Intelligence</div>
            </div>
          </div>

          <h1 className="mt-12 font-display text-3xl font-semibold leading-tight tracking-tight">
            Real-Time Transaction Monitoring &amp; Explainable AML Compliance
          </h1>
          <p className="mt-4 text-sm text-blue-100/85 leading-relaxed max-w-md">
            Multi-institution fraud surveillance combining configurable behavioral rule engines, Isolation Forest anomaly
            detection, and supervised Random Forest &amp; XGBoost ensembles with SHAP explainability.
          </p>

          <div className="mt-10 grid grid-cols-1 sm:grid-cols-2 gap-4 max-w-md">
            {[
              { title: 'Institution Isolation', desc: 'Strict tenant-level data boundaries across banks & PSPs' },
              { title: 'Explainable Scoring', desc: '0–100 calibrated risk scores with rule & SHAP attribution' },
              { title: 'Case & SAR Workflow', desc: 'End-to-end investigation timeline & compliance sign-off' },
              { title: 'Immutable Audit Trail', desc: 'Every access, rule edit, and decision logged' },
            ].map((item) => (
              <div key={item.title} className="p-3.5 rounded-md bg-white/5 border border-white/10">
                <div className="text-xs font-semibold text-white flex items-center gap-1.5">
                  <ShieldCheck className="w-3.5 h-3.5 text-blue-300" />
                  {item.title}
                </div>
                <p className="text-[11px] text-blue-100/75 mt-1">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="mt-10 pt-6 border-t border-white/15 text-xs text-blue-200/75 flex items-center justify-between">
          <span>FraudGuard Enterprise v1.0</span>
          <span>RBAC Enforced • MySQL 8.0</span>
        </div>
      </div>

      {/* Right Authentication Form Panel */}
      <div className="flex-1 flex items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-md">
          <div className="bg-white border border-slate-200 rounded-lg shadow-card p-6 sm:p-8">
            <div className="mb-6">
              <h2 className="text-xl font-semibold text-[#14161D]">
                {mode === 'login' ? 'Sign in to FraudGuard' : mode === 'forgot' ? 'Reset Account Password' : 'Set New Password'}
              </h2>
              <p className="text-xs text-slate-500 mt-1">
                {mode === 'login'
                  ? 'Enter your institutional credentials to access your role workspace.'
                  : mode === 'forgot'
                  ? 'Provide your registered email to generate a secure reset token.'
                  : 'Enter your reset token and choose a strong password.'}
              </p>
            </div>

            {error && (
              <div className="mb-4 p-3 rounded-md bg-red-50 border border-red-200 text-red-700 text-xs flex items-start gap-2">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{error}</span>
              </div>
            )}

            {info && (
              <div className="mb-4 p-3 rounded-md bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs flex items-start gap-2">
                <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{info}</span>
              </div>
            )}

            {mode === 'login' && (
              <form onSubmit={handleLogin} className="space-y-4">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Work Email</label>
                  <div className="relative">
                    <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                    <input
                      type="email"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="analyst@apexbank.io"
                      className="w-full pl-9 pr-3 py-2 text-sm border border-slate-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#084AF3]/25 focus:border-[#084AF3]"
                    />
                  </div>
                </div>
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label className="block text-xs font-medium text-slate-700">Password</label>
                    <button
                      type="button"
                      onClick={() => {
                        setError('');
                        setInfo('');
                        setMode('forgot');
                      }}
                      className="text-xs text-[#084AF3] hover:underline font-medium"
                    >
                      Forgot password?
                    </button>
                  </div>
                  <div className="relative">
                    <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                    <input
                      type="password"
                      required
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="••••••••••••"
                      className="w-full pl-9 pr-3 py-2 text-sm border border-slate-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#084AF3]/25 focus:border-[#084AF3]"
                    />
                  </div>
                </div>
                <button
                  type="submit"
                  disabled={submitting}
                  className="w-full py-2.5 px-4 bg-[#084AF3] hover:bg-[#0F3BAC] text-white text-sm font-medium rounded-md flex items-center justify-center gap-2 transition-colors disabled:opacity-60"
                >
                  {submitting ? 'Authenticating...' : 'Sign In'}
                  <ArrowRight className="w-4 h-4" />
                </button>
              </form>
            )}

            {mode === 'forgot' && (
              <form onSubmit={handleForgot} className="space-y-4">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Registered Email</label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md focus:outline-none focus:ring-2 focus:ring-[#084AF3]/25"
                  />
                </div>
                <button
                  type="submit"
                  disabled={submitting}
                  className="w-full py-2.5 bg-[#084AF3] hover:bg-[#0F3BAC] text-white text-sm font-medium rounded-md"
                >
                  {submitting ? 'Generating Token...' : 'Request Password Reset'}
                </button>
                <button
                  type="button"
                  onClick={() => setMode('login')}
                  className="w-full text-xs text-slate-600 hover:underline"
                >
                  Back to Sign In
                </button>
              </form>
            )}

            {mode === 'reset' && (
              <form onSubmit={handleReset} className="space-y-4">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Reset Token</label>
                  <div className="relative">
                    <KeyRound className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                    <input
                      type="text"
                      required
                      value={resetToken}
                      onChange={(e) => setResetToken(e.target.value)}
                      className="w-full pl-9 pr-3 py-2 text-xs font-mono border border-slate-300 rounded-md"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">New Password</label>
                  <input
                    type="password"
                    required
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md"
                  />
                </div>
                <button
                  type="submit"
                  disabled={submitting}
                  className="w-full py-2.5 bg-[#084AF3] hover:bg-[#0F3BAC] text-white text-sm font-medium rounded-md"
                >
                  Update Password
                </button>
              </form>
            )}
          </div>

          {/* Role Evaluation Quick Fill */}
          <div className="mt-5 bg-white border border-slate-200 rounded-lg p-4 shadow-card">
            <div className="flex items-center justify-between mb-2.5">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                Demo Role Quick-Fill (Password: FraudGuard@2026)
              </span>
            </div>
            <div className="grid grid-cols-2 gap-1.5">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.email}
                  type="button"
                  onClick={() => {
                    setMode('login');
                    setEmail(acc.email);
                    setPassword('FraudGuard@2026');
                  }}
                  className="text-left px-2.5 py-1.5 rounded border border-slate-200 hover:border-[#084AF3] hover:bg-[#EEF4FF]/50 transition-colors"
                >
                  <div className="text-[11px] font-semibold text-slate-800">{acc.role}</div>
                  <div className="text-[10px] text-slate-500 truncate">{acc.email}</div>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

// Corporate RegTech split-screen authentication with forgot/reset password flow
