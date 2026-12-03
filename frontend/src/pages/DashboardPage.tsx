import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  Briefcase,
  Building2,
  CheckCircle2,
  Cpu,
  FileCheck2,
  IndianRupee,
  Scale,
  ShieldAlert,
  ShieldCheck,
  Users,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useAuth } from '../context/AuthContext';
import { api, getErrorMessage } from '../lib/api';
import { KpiCard, LoadingState, PageHeader, RiskBadge, StatusPill, formatINR } from '../components/UI';

const RISK_COLORS: Record<string, string> = {
  LOW: '#059669',
  MEDIUM: '#D97706',
  HIGH: '#EA580C',
  CRITICAL: '#DC2626',
};

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .get('/analytics/dashboard/')
      .then((res) => setData(res.data))
      .catch((err) => setError(getErrorMessage(err)))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState message="Loading executive telemetry..." />;
  if (error) return <div className="p-4 bg-red-50 border border-red-200 rounded-md text-red-700 text-sm">{error}</div>;

  const kpis = data?.kpis || {};
  const role = data?.role || user?.primary_role;
  const riskPieData = Object.entries(data?.risk_distribution || {}).map(([name, value]) => ({ name, value }));

  return (
    <div>
      <PageHeader
        title={`${role.replace(/_/g, ' ')} Workspace`}
        description={`Real-time fraud surveillance & AML intelligence — ${data?.institution_name}`}
        actions={
          <>
            {role === 'FRAUD_ANALYST' && (
              <Link to="/transactions/import" className="px-3.5 py-2 bg-[#084AF3] text-white text-xs font-medium rounded-md hover:bg-[#0F3BAC]">
                Import Dataset
              </Link>
            )}
            <Link to="/reports" className="px-3.5 py-2 bg-white border border-slate-300 text-slate-700 text-xs font-medium rounded-md hover:bg-slate-50">
              Generate Reports
            </Link>
          </>
        }
      />

      {/* Role-Specific KPIs */}
      {role === 'SUPER_ADMIN' && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          <KpiCard label="Registered Institutions" value={kpis.total_institutions} icon={<Building2 className="w-5 h-5" />} accent="blue" />
          <KpiCard label="Platform Users" value={kpis.total_users} icon={<Users className="w-5 h-5" />} accent="slate" />
          <KpiCard label="Transactions Processed" value={kpis.total_transactions?.toLocaleString()} sublabel={`Vol: ${formatINR(kpis.system_volume || 0)}`} icon={<Activity className="w-5 h-5" />} accent="blue" />
          <KpiCard label="Suspicious Flagged" value={kpis.suspicious_transactions} sublabel={`Detection Rate: ${kpis.fraud_detection_rate}%`} icon={<ShieldAlert className="w-5 h-5" />} accent="amber" />
          <KpiCard label="Confirmed Fraud Cases" value={kpis.confirmed_fraud_cases} icon={<AlertTriangle className="w-5 h-5" />} accent="red" />
          <KpiCard label="Pending Investigations" value={kpis.pending_investigations} icon={<Briefcase className="w-5 h-5" />} accent="amber" />
          <KpiCard label="Active Detection Rate" value={`${kpis.fraud_detection_rate}%`} icon={<Cpu className="w-5 h-5" />} accent="emerald" />
          <KpiCard label="System Volume" value={formatINR(kpis.system_volume || 0)} icon={<IndianRupee className="w-5 h-5" />} accent="blue" />
        </div>
      )}

      {role === 'INSTITUTION_ADMIN' && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mb-6">
          <KpiCard label="Institution Volume" value={formatINR(kpis.institution_volume || 0)} sublabel={`${kpis.total_transactions} transactions`} icon={<IndianRupee className="w-5 h-5" />} accent="blue" />
          <KpiCard label="Suspicious Transactions" value={kpis.suspicious_transactions} sublabel={`${kpis.high_risk_transactions} High / Critical`} icon={<ShieldAlert className="w-5 h-5" />} accent="amber" />
          <KpiCard label="Active Investigations" value={kpis.active_investigations} sublabel={`${kpis.confirmed_fraud_cases} Confirmed Fraud`} icon={<Briefcase className="w-5 h-5" />} accent="red" />
        </div>
      )}

      {role === 'FRAUD_ANALYST' && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          <KpiCard label="Assigned / Open Alerts" value={kpis.assigned_transactions} icon={<AlertTriangle className="w-5 h-5" />} accent="blue" />
          <KpiCard label="High-Risk Alerts" value={kpis.high_risk_alerts} icon={<ShieldAlert className="w-5 h-5" />} accent="red" />
          <KpiCard label="Pending Investigations" value={kpis.pending_investigations} icon={<Briefcase className="w-5 h-5" />} accent="amber" />
          <KpiCard label="Investigations Completed" value={kpis.investigations_completed} icon={<CheckCircle2 className="w-5 h-5" />} accent="emerald" />
        </div>
      )}

      {role === 'FRAUD_INVESTIGATION_OFFICER' && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          <KpiCard label="Assigned Cases" value={kpis.assigned_cases} icon={<Briefcase className="w-5 h-5" />} accent="blue" />
          <KpiCard label="Under Investigation" value={kpis.under_investigation} icon={<Activity className="w-5 h-5" />} accent="amber" />
          <KpiCard label="Escalated to Compliance" value={kpis.escalated_cases} icon={<Scale className="w-5 h-5" />} accent="red" />
          <KpiCard label="Resolved Cases" value={kpis.resolved_cases} icon={<CheckCircle2 className="w-5 h-5" />} accent="emerald" />
        </div>
      )}

      {role === 'COMPLIANCE_OFFICER' && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          <KpiCard label="Escalated Cases" value={kpis.escalated_cases} icon={<Scale className="w-5 h-5" />} accent="amber" />
          <KpiCard label="Pending Compliance Reviews" value={kpis.pending_compliance_reviews} icon={<FileCheck2 className="w-5 h-5" />} accent="red" />
          <KpiCard label="High-Risk Customers" value={kpis.high_risk_customers} icon={<Users className="w-5 h-5" />} accent="amber" />
          <KpiCard label="SARs Finalized" value={kpis.sar_finalized} icon={<ShieldCheck className="w-5 h-5" />} accent="emerald" />
        </div>
      )}

      {role === 'AUDITOR' && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          <KpiCard label="Audit Log Events" value={kpis.total_audit_events} icon={<Activity className="w-5 h-5" />} accent="blue" />
          <KpiCard label="Failed Login Attempts" value={kpis.failed_logins} icon={<ShieldAlert className="w-5 h-5" />} accent="red" />
          <KpiCard label="Total Investigations" value={kpis.total_investigations} icon={<Briefcase className="w-5 h-5" />} accent="slate" />
          <KpiCard label="Compliance Reviews" value={kpis.compliance_reviews} icon={<ShieldCheck className="w-5 h-5" />} accent="emerald" />
        </div>
      )}

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5 mb-6">
        <div className="lg:col-span-2 bg-white border border-slate-200 rounded-lg p-5 shadow-card">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-sm font-semibold text-[#14161D]">Transaction &amp; Fraud Trend</h3>
              <p className="text-xs text-slate-500">Daily total transactions vs high/critical risk detections</p>
            </div>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data?.trend_series || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#64748B' }} />
                <YAxis tick={{ fontSize: 11, fill: '#64748B' }} />
                <Tooltip />
                <Area type="monotone" dataKey="total" name="Total Tx" stroke="#084AF3" fill="#084AF3" fillOpacity={0.12} strokeWidth={2} />
                <Area type="monotone" dataKey="suspicious" name="High/Critical Risk" stroke="#DC2626" fill="#DC2626" fillOpacity={0.16} strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-card">
          <h3 className="text-sm font-semibold text-[#14161D]">Risk Tier Distribution</h3>
          <p className="text-xs text-slate-500 mb-3">Transactions segmented by assigned risk band</p>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={riskPieData} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius={48} outerRadius={78} paddingAngle={2}>
                  {riskPieData.map((entry) => (
                    <Cell key={entry.name} fill={RISK_COLORS[entry.name] || '#64748B'} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="grid grid-cols-2 gap-2 mt-2">
            {riskPieData.map((d) => (
              <div key={d.name} className="flex items-center justify-between text-xs px-2 py-1 bg-slate-50 rounded border border-slate-100">
                <span className="flex items-center gap-1.5 font-medium text-slate-700">
                  <span className="w-2 h-2 rounded-full" style={{ backgroundColor: RISK_COLORS[d.name] || '#64748B' }} />
                  {d.name}
                </span>
                <span className="font-mono font-semibold text-slate-900">{String(d.value)}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Role-Specific Bottom Sections */}
      {role === 'SUPER_ADMIN' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-card">
            <h3 className="text-sm font-semibold text-[#14161D] mb-3">Institution-Wise Fraud Statistics</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500 text-left">
                    <th className="py-2 font-medium">Institution</th>
                    <th className="py-2 font-medium text-right">Transactions</th>
                    <th className="py-2 font-medium text-right">High/Critical</th>
                    <th className="py-2 font-medium text-right">Volume</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(data?.institution_stats || []).map((inst: any) => (
                    <tr key={inst.id}>
                      <td className="py-2.5 font-medium text-slate-800">{inst.name} <span className="text-slate-400 font-mono">({inst.code})</span></td>
                      <td className="py-2.5 text-right tabular-nums">{inst.transactions}</td>
                      <td className="py-2.5 text-right tabular-nums text-red-600 font-semibold">{inst.suspicious}</td>
                      <td className="py-2.5 text-right tabular-nums">{formatINR(inst.volume)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-card">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-semibold text-[#14161D]">Held-Out Test Model Performance</h3>
              <Link to="/data-science/analytics" className="text-xs text-[#084AF3] hover:underline flex items-center gap-1">
                Model Lab <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data?.model_performance || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="model_type" tick={{ fontSize: 10, fill: '#64748B' }} />
                  <YAxis domain={[0, 1]} tick={{ fontSize: 11, fill: '#64748B' }} />
                  <Tooltip />
                  <Bar dataKey="f1_score" name="F1-Score" fill="#084AF3" radius={[3, 3, 0, 0]} />
                  <Bar dataKey="pr_auc" name="PR-AUC" fill="#012371" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {role === 'INSTITUTION_ADMIN' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-card">
            <h3 className="text-sm font-semibold text-[#14161D] mb-3">Analyst &amp; Officer Workload</h3>
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500 text-left">
                  <th className="py-2">Staff Member</th>
                  <th className="py-2">Role</th>
                  <th className="py-2 text-right">Assigned Alerts</th>
                  <th className="py-2 text-right">Resolved Cases</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(data?.analyst_performance || []).map((a: any, idx: number) => (
                  <tr key={idx}>
                    <td className="py-2.5 font-medium text-slate-800">{a.name}</td>
                    <td className="py-2.5 text-slate-500">{a.role.replace(/_/g, ' ')}</td>
                    <td className="py-2.5 text-right font-mono">{a.assigned_alerts}</td>
                    <td className="py-2.5 text-right font-mono text-emerald-700">{a.resolved_cases}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-card">
            <h3 className="text-sm font-semibold text-[#14161D] mb-3">Recent Institution Alerts</h3>
            <div className="space-y-2">
              {(data?.recent_alerts || []).map((al: any) => (
                <div key={al.id} className="p-2.5 rounded border border-slate-100 bg-slate-50/50 flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <div className="text-xs font-mono font-semibold text-slate-800">{al.alert_code}</div>
                    <div className="text-[11px] text-slate-500 truncate">{al.detection_reason}</div>
                  </div>
                  <RiskBadge level={al.severity} score={al.risk_score} />
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {role === 'FRAUD_ANALYST' && (
        <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-card">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-[#14161D]">Recent Suspicious Transactions</h3>
            <Link to="/alerts" className="text-xs text-[#084AF3] hover:underline">Open Alert Center</Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500 text-left">
                  <th className="py-2">Transaction ID</th>
                  <th className="py-2">Location</th>
                  <th className="py-2 text-right">Amount</th>
                  <th className="py-2 text-right">Risk</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(data?.recent_suspicious || []).map((t: any) => (
                  <tr key={t.id}>
                    <td className="py-2.5 font-mono font-medium text-slate-800">{t.transaction_id}</td>
                    <td className="py-2.5 text-slate-600">{t.origin_location}</td>
                    <td className="py-2.5 text-right font-mono">{formatINR(t.amount, t.currency)}</td>
                    <td className="py-2.5 text-right"><RiskBadge level={t.risk_level} score={t.fraud_risk_score} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {(role === 'FRAUD_INVESTIGATION_OFFICER' || role === 'COMPLIANCE_OFFICER' || role === 'AUDITOR') && (
        <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-card">
          <h3 className="text-sm font-semibold text-[#14161D] mb-3">
            {role === 'FRAUD_INVESTIGATION_OFFICER' ? 'Recent Investigation Cases' : role === 'COMPLIANCE_OFFICER' ? 'Compliance Review Queue' : 'Recent Audit Activity'}
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500 text-left">
                  <th className="py-2">Reference</th>
                  <th className="py-2">Details</th>
                  <th className="py-2">Status</th>
                  <th className="py-2 text-right">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(data?.recent_cases || data?.pending_reviews || data?.recent_activities || []).map((row: any) => (
                  <tr key={row.id}>
                    <td className="py-2.5 font-mono font-semibold text-slate-800">
                      {row.case_number || row.review_code || row.action}
                    </td>
                    <td className="py-2.5 text-slate-600">
                      {row.outcome || row.regulatory_reference || row.actor_email || 'Pending'}
                    </td>
                    <td className="py-2.5">
                      <StatusPill status={row.status || row.decision || 'SUCCESS'} />
                    </td>
                    <td className="py-2.5 text-right text-slate-500 tabular-nums">
                      {new Date(row.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

// Renders 6 distinct role-tailored operational dashboards from live backend telemetry
