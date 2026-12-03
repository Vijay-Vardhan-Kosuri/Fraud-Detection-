import React, { useEffect, useState } from 'react';
import { CheckCircle2, FileWarning, ShieldCheck, XCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api, getErrorMessage } from '../lib/api';
import {
  EmptyState,
  LoadingState,
  Modal,
  PageHeader,
  RiskBadge,
  StatusPill,
  formatINR,
} from '../components/UI';

export const CompliancePage: React.FC<{ reportsView?: boolean }> = ({ reportsView = false }) => {
  const { hasPermission } = useAuth();
  const canDecide = hasPermission('compliance.decide');

  const [reviews, setReviews] = useState<any[]>([]);
  const [selected, setSelected] = useState<any>(null);
  const [decision, setDecision] = useState('SAR_FILED');
  const [notes, setNotes] = useState('');
  const [regRef, setRegRef] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadReviews = async () => {
    setLoading(true);
    try {
      const res = await api.get('/compliance/reviews/?page_size=50');
      setReviews(res.data.results || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReviews();
  }, []);

  const submitDecision = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected) return;
    setError('');
    try {
      await api.post(`/compliance/reviews/${selected.id}/submit_decision/`, {
        decision,
        decision_notes: notes,
        regulatory_reference: regRef,
      });
      setSelected(null);
      setNotes('');
      setRegRef('');
      loadReviews();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const rowsToShow = reportsView ? reviews.filter((r) => r.is_finalized) : reviews;

  return (
    <div>
      <PageHeader
        title={reportsView ? 'Finalized Regulatory Compliance Records' : 'AML Compliance & Regulatory Reviews'}
        description={
          reportsView
            ? 'Submitted Suspicious Activity Reports (SAR) and finalized AML compliance outcomes.'
            : 'Review escalated fraud investigations, examine AML indicators, and finalize regulatory decisions.'
        }
      />

      {error && <div className="mb-4 p-3 rounded bg-red-50 border border-red-200 text-red-700 text-xs">{error}</div>}

      <div className="bg-white border border-slate-200 rounded-lg shadow-card overflow-hidden">
        {loading ? (
          <LoadingState />
        ) : rowsToShow.length === 0 ? (
          <EmptyState title="No compliance reviews available" subtitle="Escalated investigations requiring AML review appear in this queue." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-slate-600 text-left">
                  <th className="px-4 py-3">Review Code</th>
                  <th className="px-4 py-3">Case / Tx</th>
                  <th className="px-4 py-3">Customer</th>
                  <th className="px-4 py-3 text-right">Amount</th>
                  <th className="px-4 py-3">AML Indicators</th>
                  <th className="px-4 py-3">Decision</th>
                  <th className="px-4 py-3">Reg Ref</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rowsToShow.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3 font-mono font-semibold text-slate-900">{r.review_code}</td>
                    <td className="px-4 py-3">
                      <div className="font-mono font-medium text-slate-800">{r.case_number}</div>
                      <div className="text-[11px] font-mono text-slate-500">{r.transaction_code}</div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-800">{r.customer_code}</div>
                      <RiskBadge level={r.aml_risk_rating} score={r.fraud_risk_score} />
                    </td>
                    <td className="px-4 py-3 text-right font-mono font-semibold">{formatINR(r.transaction_amount, r.transaction_currency)}</td>
                    <td className="px-4 py-3 max-w-xs">
                      <div className="flex flex-wrap gap-1">
                        {(r.aml_indicators || []).slice(0, 3).map((ind: string, i: number) => (
                          <span key={i} className="px-1.5 py-0.5 text-[10px] bg-slate-100 border border-slate-200 rounded text-slate-700">
                            {ind}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="px-4 py-3"><StatusPill status={r.decision} /></td>
                    <td className="px-4 py-3 font-mono text-slate-600">{r.regulatory_reference || '—'}</td>
                    <td className="px-4 py-3 text-right">
                      <button
                        onClick={() => {
                          setSelected(r);
                          setNotes(r.decision_notes || '');
                          setRegRef(r.regulatory_reference || '');
                        }}
                        className="px-2.5 py-1 border border-slate-200 rounded hover:border-[#084AF3] hover:text-[#084AF3] font-medium"
                      >
                        {canDecide && !r.is_finalized ? 'Review & Decide' : 'Inspect'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Modal open={!!selected} onClose={() => setSelected(null)} title={`Compliance Review — ${selected?.review_code || ''}`}>
        {selected && (
          <div className="space-y-4 text-xs">
            <div className="p-3.5 bg-slate-50 rounded border border-slate-200 space-y-1.5">
              <div><strong>Case:</strong> {selected.case_number} • <strong>Transaction:</strong> {selected.transaction_code} ({formatINR(selected.transaction_amount, selected.transaction_currency)})</div>
              <div><strong>Investigation Findings:</strong> {selected.investigation_findings || 'No investigator summary recorded.'}</div>
              <div><strong>AML Indicators:</strong> {(selected.aml_indicators || []).join(', ')}</div>
            </div>

            {canDecide && !selected.is_finalized ? (
              <form onSubmit={submitDecision} className="space-y-3">
                <div>
                  <label className="block font-medium text-slate-700 mb-1">Compliance Outcome</label>
                  <select value={decision} onChange={(e) => setDecision(e.target.value)} className="w-full px-3 py-1.5 border border-slate-300 rounded">
                    <option value="SAR_FILED">Finalize Suspicious Activity Report (SAR)</option>
                    <option value="APPROVED">Approve Investigation Outcome</option>
                    <option value="REJECTED">Reject — Return for Re-investigation</option>
                  </select>
                </div>
                <div>
                  <label className="block font-medium text-slate-700 mb-1">Regulatory Filing Reference (Optional, auto-generated if blank)</label>
                  <input value={regRef} onChange={(e) => setRegRef(e.target.value)} placeholder="e.g. FIU-IND-2026-00941" className="w-full px-3 py-1.5 border border-slate-300 rounded font-mono" />
                </div>
                <div>
                  <label className="block font-medium text-slate-700 mb-1">Compliance Decision Rationale</label>
                  <textarea required rows={3} value={notes} onChange={(e) => setNotes(e.target.value)} className="w-full px-3 py-1.5 border border-slate-300 rounded" />
                </div>
                <div className="flex justify-end gap-2 pt-2">
                  <button type="button" onClick={() => setSelected(null)} className="px-3 py-1.5 border border-slate-300 rounded">Cancel</button>
                  <button type="submit" className="inline-flex items-center gap-1.5 px-4 py-1.5 bg-[#084AF3] text-white rounded font-medium">
                    <ShieldCheck className="w-3.5 h-3.5" /> Record Regulatory Decision
                  </button>
                </div>
              </form>
            ) : (
              <div className="p-3 bg-emerald-50 border border-emerald-200 rounded text-emerald-900">
                <div><strong>Status:</strong> {selected.decision} • <strong>Ref:</strong> {selected.regulatory_reference || '—'}</div>
                <div className="mt-1">{selected.decision_notes}</div>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
};

// AML compliance queue and regulatory SAR filing interface
