import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Briefcase, CheckCircle, MessageSquare, Search, ShieldAlert, UserPlus } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api, getErrorMessage } from '../lib/api';
import {
  EmptyState,
  LoadingState,
  Modal,
  PageHeader,
  Pagination,
  RiskBadge,
  StatusPill,
  formatINR,
} from '../components/UI';

export const AlertsPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const navigate = useNavigate();
  const [alerts, setAlerts] = useState<any[]>([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [severity, setSeverity] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [ordering, setOrdering] = useState('-risk_score');
  const [selected, setSelected] = useState<any>(null);
  const [staff, setStaff] = useState<any[]>([]);
  const [assigneeId, setAssigneeId] = useState('');
  const [comment, setComment] = useState('');
  const [error, setError] = useState('');

  const loadAlerts = async (p = page) => {
    setLoading(true);
    try {
      const params: Record<string, string | number> = { page: p, ordering };
      if (search) params.search = search;
      if (severity) params.severity = severity;
      if (statusFilter) params.status = statusFilter;
      const res = await api.get('/detection/alerts/', { params });
      setAlerts(res.data.results || []);
      setCount(res.data.count || 0);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAlerts(1);
  }, [severity, statusFilter, ordering]);

  useEffect(() => {
    if (hasPermission('users.view')) {
      api
        .get('/auth/users/?page_size=50')
        .then((res) => setStaff(res.data.results || []))
        .catch(() => {});
    }
  }, []);

  const handleAssign = async () => {
    if (!selected) return;
    try {
      const res = await api.post(`/detection/alerts/${selected.id}/assign/`, { assigned_to: assigneeId || undefined });
      setSelected(res.data);
      loadAlerts(page);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleMarkReviewed = async (id: string) => {
    try {
      const res = await api.post(`/detection/alerts/${id}/mark_reviewed/`, { comment });
      setSelected(res.data);
      loadAlerts(page);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleCreateInvestigation = async (id: string) => {
    try {
      const res = await api.post(`/detection/alerts/${id}/create_investigation/`, {
        assigned_officer: assigneeId || undefined,
      });
      setSelected(null);
      navigate(`/investigations?case=${res.data.investigation_id}`);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleEscalate = async (id: string) => {
    try {
      const res = await api.post(`/detection/alerts/${id}/escalate/`, { comment });
      setSelected(res.data);
      loadAlerts(page);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div>
      <PageHeader
        title="Fraud Alert Center"
        description="Triage, assign, review, and escalate suspicious transaction alerts into structured investigations."
      />

      {error && <div className="mb-4 p-3 rounded bg-red-50 border border-red-200 text-red-700 text-xs">{error}</div>}

      <div className="bg-white border border-slate-200 rounded-lg p-4 mb-5 shadow-card grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        <div className="relative lg:col-span-2">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && loadAlerts(1)}
            placeholder="Search Alert ID, Tx ID, Customer, Reason..."
            className="w-full pl-9 pr-3 py-1.5 text-xs border border-slate-300 rounded-md"
          />
        </div>
        <select value={severity} onChange={(e) => setSeverity(e.target.value)} className="px-2.5 py-1.5 text-xs border border-slate-300 rounded-md">
          <option value="">All Severities</option>
          <option value="CRITICAL">Critical</option>
          <option value="HIGH">High</option>
          <option value="MEDIUM">Medium</option>
          <option value="LOW">Low</option>
        </select>
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="px-2.5 py-1.5 text-xs border border-slate-300 rounded-md">
          <option value="">All Statuses</option>
          <option value="NEW">New</option>
          <option value="ASSIGNED">Assigned</option>
          <option value="REVIEWED">Reviewed</option>
          <option value="ESCALATED">Escalated</option>
          <option value="RESOLVED">Resolved</option>
        </select>
        <select value={ordering} onChange={(e) => setOrdering(e.target.value)} className="px-2.5 py-1.5 text-xs border border-slate-300 rounded-md">
          <option value="-risk_score">Highest Risk First</option>
          <option value="-created_at">Newest First</option>
          <option value="created_at">Oldest First</option>
        </select>
      </div>

      <div className="bg-white border border-slate-200 rounded-lg shadow-card overflow-hidden">
        {loading ? (
          <LoadingState />
        ) : alerts.length === 0 ? (
          <EmptyState title="No alerts match current filters" subtitle="Suspicious transactions scored >= Medium threshold appear here automatically." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-slate-600 text-left">
                  <th className="px-4 py-3 font-semibold">Alert / Tx ID</th>
                  <th className="px-4 py-3 font-semibold">Customer</th>
                  <th className="px-4 py-3 font-semibold text-right">Amount</th>
                  <th className="px-4 py-3 font-semibold">Risk</th>
                  <th className="px-4 py-3 font-semibold">Detection Reason</th>
                  <th className="px-4 py-3 font-semibold">Assignee</th>
                  <th className="px-4 py-3 font-semibold">Status</th>
                  <th className="px-4 py-3 font-semibold text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {alerts.map((al) => (
                  <tr key={al.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3">
                      <div className="font-mono font-semibold text-slate-900">{al.alert_code}</div>
                      <div className="text-[11px] font-mono text-slate-500">{al.transaction_code}</div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-800">{al.customer_code}</div>
                      <div className="text-[11px] text-slate-500">{al.origin_location}</div>
                    </td>
                    <td className="px-4 py-3 text-right font-mono font-semibold text-slate-900 tabular-nums">
                      {formatINR(al.transaction_amount, al.transaction_currency)}
                    </td>
                    <td className="px-4 py-3"><RiskBadge level={al.severity} score={al.risk_score} /></td>
                    <td className="px-4 py-3 max-w-xs truncate text-slate-600" title={al.detection_reason}>
                      {al.detection_reason}
                    </td>
                    <td className="px-4 py-3 text-slate-700">{al.assigned_to_name || 'Unassigned'}</td>
                    <td className="px-4 py-3"><StatusPill status={al.status} /></td>
                    <td className="px-4 py-3 text-right">
                      <button
                        onClick={() => {
                          setSelected(al);
                          setComment(al.analyst_comment || '');
                          setAssigneeId(al.assigned_to ? String(al.assigned_to) : '');
                        }}
                        className="px-2.5 py-1 rounded border border-slate-200 hover:border-[#084AF3] hover:text-[#084AF3] font-medium"
                      >
                        Triage
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <Pagination page={page} totalCount={count} onPageChange={(p) => { setPage(p); loadAlerts(p); }} />
      </div>

      {/* Alert Triage Modal */}
      <Modal open={!!selected} onClose={() => setSelected(null)} title={`Alert Triage — ${selected?.alert_code || ''}`} maxWidth="max-w-2xl">
        {selected && (
          <div className="space-y-4 text-xs">
            <div className="p-3.5 bg-slate-50 rounded-lg border border-slate-200 space-y-2">
              <div className="flex items-center justify-between">
                <span className="font-mono font-bold text-slate-900">{selected.transaction_code}</span>
                <RiskBadge level={selected.severity} score={selected.risk_score} />
              </div>
              <p className="text-slate-700">{selected.risk_assessment_detail?.explanation_text || selected.detection_reason}</p>
            </div>

            {hasPermission('alerts.triage') && (
              <>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 items-end">
                  <div className="sm:col-span-2">
                    <label className="block font-medium text-slate-700 mb-1">Assign Analyst / Officer</label>
                    <select value={assigneeId} onChange={(e) => setAssigneeId(e.target.value)} className="w-full px-2.5 py-1.5 border border-slate-300 rounded">
                      <option value="">Assign to myself</option>
                      {staff.map((u) => (
                        <option key={u.id} value={u.id}>
                          {u.full_name} ({u.primary_role.replace(/_/g, ' ')})
                        </option>
                      ))}
                    </select>
                  </div>
                  <button
                    onClick={handleAssign}
                    className="inline-flex items-center justify-center gap-1.5 px-3 py-1.5 border border-slate-300 rounded bg-white hover:bg-slate-50 font-medium"
                  >
                    <UserPlus className="w-3.5 h-3.5" /> Assign
                  </button>
                </div>

                <div>
                  <label className="block font-medium text-slate-700 mb-1">Analyst Triage Notes</label>
                  <textarea
                    rows={3}
                    value={comment}
                    onChange={(e) => setComment(e.target.value)}
                    placeholder="Document initial review rationale..."
                    className="w-full px-3 py-2 border border-slate-300 rounded"
                  />
                </div>

                <div className="flex flex-wrap justify-between gap-2 pt-3 border-t border-slate-200">
                  <div className="flex gap-2">
                    <button
                      onClick={() => handleMarkReviewed(selected.id)}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded font-medium"
                    >
                      <CheckCircle className="w-3.5 h-3.5" /> Mark Reviewed
                    </button>
                    <button
                      onClick={() => handleEscalate(selected.id)}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-amber-600 hover:bg-amber-700 text-white rounded font-medium"
                    >
                      <ShieldAlert className="w-3.5 h-3.5" /> Escalate
                    </button>
                  </div>

                  {selected.investigation_id ? (
                    <button
                      onClick={() => navigate(`/investigations?case=${selected.investigation_id}`)}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-[#084AF3] text-white rounded font-medium"
                    >
                      <Briefcase className="w-3.5 h-3.5" /> Open Linked Investigation
                    </button>
                  ) : (
                    hasPermission('investigations.create') && (
                      <button
                        onClick={() => handleCreateInvestigation(selected.id)}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-[#012371] hover:bg-[#084AF3] text-white rounded font-medium"
                      >
                        <Briefcase className="w-3.5 h-3.5" /> Create Investigation Case
                      </button>
                    )
                  )}
                </div>
              </>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
};

// Alert triage modal supports assignment, comments, escalation, and investigation creation
