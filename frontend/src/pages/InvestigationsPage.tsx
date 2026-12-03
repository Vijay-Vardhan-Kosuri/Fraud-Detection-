import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { FilePlus2, MessageSquarePlus, Scale, ShieldCheck, Upload } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api, getErrorMessage } from '../lib/api';
import {
  EmptyState,
  LoadingState,
  PageHeader,
  RiskBadge,
  StatusPill,
  formatINR,
} from '../components/UI';

export const InvestigationsPage: React.FC<{ viewMode?: 'all' | 'assigned' | 'escalated' | 'history' }> = ({
  viewMode = 'all',
}) => {
  const { user, hasPermission } = useAuth();
  const [searchParams] = useSearchParams();
  const [cases, setCases] = useState<any[]>([]);
  const [selected, setSelected] = useState<any>(null);
  const [officers, setOfficers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [noteText, setNoteText] = useState('');
  const [noteType, setNoteType] = useState('FINDING');
  const [evTitle, setEvTitle] = useState('');
  const [evFile, setEvFile] = useState<File | null>(null);
  const [outcome, setOutcome] = useState('CONFIRMED_FRAUD');
  const [findingsSummary, setFindingsSummary] = useState('');
  const [finalReport, setFinalReport] = useState('');

  const canWork = hasPermission('investigations.work');
  const canCreate = hasPermission('investigations.create');
  const canEscalate = hasPermission('investigations.escalate');

  const loadCases = async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = { page_size: '50' };
      if (viewMode === 'assigned' && user) params.assigned_officer = String(user.id);
      if (viewMode === 'escalated') params.status = 'ESCALATED';
      if (viewMode === 'history') params.status = 'RESOLVED';
      const res = await api.get('/investigations/cases/', { params });
      const list = res.data.results || [];
      setCases(list);
      const paramCase = searchParams.get('case');
      if (paramCase) {
        const match = list.find((c: any) => c.id === paramCase);
        if (match) setSelected(match);
      } else if (list.length > 0 && !selected) {
        setSelected(list[0]);
      } else if (selected) {
        const refreshed = list.find((c: any) => c.id === selected.id);
        if (refreshed) setSelected(refreshed);
      }
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCases();
    if (hasPermission('users.view')) {
      api.get('/auth/users/?page_size=50').then((r) => setOfficers(r.data.results || [])).catch(() => {});
    }
  }, [viewMode]);

  const refreshSelected = async (id: string) => {
    const res = await api.get(`/investigations/cases/${id}/`);
    setSelected(res.data);
    loadCases();
  };

  const handleAddNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected || !noteText.trim()) return;
    setError('');
    try {
      await api.post(`/investigations/cases/${selected.id}/add_note/`, {
        content: noteText,
        note_type: noteType,
      });
      setNoteText('');
      await refreshSelected(selected.id);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleUploadEvidence = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected) return;
    setError('');
    try {
      const fd = new FormData();
      fd.append('title', evTitle || 'Supporting Documentation');
      if (evFile) fd.append('file', evFile);
      await api.post(`/investigations/cases/${selected.id}/upload_evidence/`, fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setEvTitle('');
      setEvFile(null);
      await refreshSelected(selected.id);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleSubmitDecision = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected) return;
    setError('');
    try {
      await api.post(`/investigations/cases/${selected.id}/submit_decision/`, {
        outcome,
        findings_summary: findingsSummary || selected.findings_summary,
        final_report: finalReport,
      });
      await refreshSelected(selected.id);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleEscalate = async () => {
    if (!selected) return;
    setError('');
    try {
      await api.post(`/investigations/cases/${selected.id}/escalate/`, {
        reason: findingsSummary || 'Escalated for AML & regulatory compliance review.',
        findings_summary: findingsSummary || selected.findings_summary,
      });
      await refreshSelected(selected.id);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleAssignOfficer = async (officerId: string) => {
    if (!selected || !officerId) return;
    try {
      await api.post(`/investigations/cases/${selected.id}/assign/`, { assigned_officer: officerId });
      await refreshSelected(selected.id);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const titles: Record<string, string> = {
    all: 'Investigation Case Management',
    assigned: 'My Assigned Investigations',
    escalated: 'Escalated Cases',
    history: 'Resolved Investigation History',
  };

  return (
    <div>
      <PageHeader
        title={titles[viewMode]}
        description="Structured case lifecycle: New Alert → Assigned → Under Investigation → Escalated → Reviewed → Resolved."
      />

      {error && <div className="mb-4 p-3 rounded bg-red-50 border border-red-200 text-red-700 text-xs">{error}</div>}

      {loading ? (
        <LoadingState />
      ) : cases.length === 0 ? (
        <EmptyState title="No investigation cases found" subtitle="Create cases from Fraud Alerts or adjust the selected investigation view." />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          {/* Case List */}
          <div className="lg:col-span-4 bg-white border border-slate-200 rounded-lg shadow-card overflow-hidden max-h-[820px] flex flex-col">
            <div className="px-4 py-3 border-b border-slate-200 text-xs font-semibold text-slate-700">
              Cases ({cases.length})
            </div>
            <div className="flex-1 overflow-y-auto divide-y divide-slate-100">
              {cases.map((c) => (
                <button
                  key={c.id}
                  onClick={() => setSelected(c)}
                  className={`w-full text-left px-4 py-3 hover:bg-slate-50 transition-colors ${
                    selected?.id === c.id ? 'bg-[#EEF4FF]/70 border-l-2 border-[#084AF3]' : ''
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-xs font-bold text-slate-900">{c.case_number}</span>
                    <StatusPill status={c.status} />
                  </div>
                  <div className="text-xs text-slate-700 mt-1 flex items-center justify-between">
                    <span>{c.transaction_code}</span>
                    <span className="font-mono font-semibold">{formatINR(c.transaction_amount, c.transaction_currency)}</span>
                  </div>
                  <div className="flex items-center justify-between mt-1.5 text-[11px] text-slate-500">
                    <span>{c.assigned_officer_name || 'Unassigned'}</span>
                    <RiskBadge level={c.priority} score={c.fraud_risk_score} />
                  </div>
                </button>
              ))}
            </div>
          </div>

          {/* Case Workspace */}
          <div className="lg:col-span-8 space-y-5">
            {selected && (
              <>
                <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-card text-xs space-y-4">
                  <div className="flex flex-wrap items-start justify-between gap-3 pb-3 border-b border-slate-100">
                    <div>
                      <div className="flex items-center gap-2">
                        <h2 className="text-base font-mono font-bold text-[#14161D]">{selected.case_number}</h2>
                        <StatusPill status={selected.status} />
                        <StatusPill status={selected.outcome} />
                      </div>
                      <p className="text-slate-500 mt-1">
                        Tx: <span className="font-mono">{selected.transaction_code}</span> • Customer:{' '}
                        <span className="font-mono">{selected.customer_code}</span> • Amount:{' '}
                        <strong>{formatINR(selected.transaction_amount, selected.transaction_currency)}</strong>
                      </p>
                    </div>
                    {canCreate && (
                      <select
                        value={selected.assigned_officer || ''}
                        onChange={(e) => handleAssignOfficer(e.target.value)}
                        className="px-2.5 py-1.5 border border-slate-300 rounded text-xs"
                      >
                        <option value="">Assign Officer...</option>
                        {officers.map((o) => (
                          <option key={o.id} value={o.id}>
                            {o.full_name} ({o.primary_role.replace(/_/g, ' ')})
                          </option>
                        ))}
                      </select>
                    )}
                  </div>

                  <div className="p-3 bg-slate-50 rounded border border-slate-200">
                    <div className="font-semibold text-slate-700 mb-1">Automated Detection Explanation</div>
                    <p className="text-slate-600 leading-relaxed">{selected.detection_explanation}</p>
                  </div>

                  {selected.findings_summary && (
                    <div className="p-3 bg-blue-50/50 rounded border border-blue-200">
                      <div className="font-semibold text-[#012371] mb-1">Investigator Findings Summary</div>
                      <p className="text-slate-700">{selected.findings_summary}</p>
                    </div>
                  )}
                </div>

                {/* Notes & Evidence */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-5 text-xs">
                  <div className="bg-white border border-slate-200 rounded-lg p-4 shadow-card space-y-3">
                    <div className="font-semibold text-slate-800 flex items-center gap-1.5">
                      <MessageSquarePlus className="w-4 h-4 text-[#084AF3]" /> Investigation Notes
                    </div>
                    <div className="space-y-2 max-h-48 overflow-y-auto">
                      {(selected.notes || []).map((n: any) => (
                        <div key={n.id} className="p-2.5 rounded bg-slate-50 border border-slate-200">
                          <div className="flex justify-between text-[11px] text-slate-500 mb-1">
                            <span className="font-semibold text-slate-700">{n.author_name} ({n.note_type})</span>
                            <span>{new Date(n.created_at).toLocaleString()}</span>
                          </div>
                          <p className="text-slate-700">{n.content}</p>
                        </div>
                      ))}
                      {(selected.notes || []).length === 0 && <p className="text-slate-400">No notes added yet.</p>}
                    </div>
                    {canWork && selected.status !== 'RESOLVED' && (
                      <form onSubmit={handleAddNote} className="space-y-2 pt-2 border-t border-slate-100">
                        <select value={noteType} onChange={(e) => setNoteType(e.target.value)} className="w-full px-2.5 py-1.5 border border-slate-300 rounded">
                          <option value="FINDING">Investigation Finding</option>
                          <option value="INFO_REQUEST">Request Additional Info</option>
                          <option value="ANALYST_NOTE">Analyst Note</option>
                        </select>
                        <textarea
                          rows={2}
                          required
                          value={noteText}
                          onChange={(e) => setNoteText(e.target.value)}
                          placeholder="Add case finding or info request..."
                          className="w-full px-2.5 py-1.5 border border-slate-300 rounded"
                        />
                        <button type="submit" className="px-3 py-1.5 bg-[#012371] text-white rounded font-medium">
                          Add Note
                        </button>
                      </form>
                    )}
                  </div>

                  <div className="bg-white border border-slate-200 rounded-lg p-4 shadow-card space-y-3">
                    <div className="font-semibold text-slate-800 flex items-center gap-1.5">
                      <FilePlus2 className="w-4 h-4 text-[#084AF3]" /> Supporting Evidence
                    </div>
                    <div className="space-y-2 max-h-48 overflow-y-auto">
                      {(selected.evidence_items || []).map((ev: any) => (
                        <div key={ev.id} className="p-2.5 rounded bg-slate-50 border border-slate-200 flex items-center justify-between">
                          <div>
                            <div className="font-semibold text-slate-800">{ev.title}</div>
                            <div className="text-[11px] text-slate-500">{ev.file_name || 'Metadata record'} • {ev.uploaded_by_name}</div>
                          </div>
                          {ev.file && (
                            <a href={ev.file} target="_blank" rel="noreferrer" className="text-[#084AF3] hover:underline font-medium">
                              Open
                            </a>
                          )}
                        </div>
                      ))}
                      {(selected.evidence_items || []).length === 0 && <p className="text-slate-400">No evidence uploaded yet.</p>}
                    </div>
                    {canWork && selected.status !== 'RESOLVED' && (
                      <form onSubmit={handleUploadEvidence} className="space-y-2 pt-2 border-t border-slate-100">
                        <input
                          required
                          value={evTitle}
                          onChange={(e) => setEvTitle(e.target.value)}
                          placeholder="Evidence title (e.g. Device IP Trace)"
                          className="w-full px-2.5 py-1.5 border border-slate-300 rounded"
                        />
                        <input type="file" onChange={(e) => setEvFile(e.target.files?.[0] || null)} className="w-full text-[11px]" />
                        <button type="submit" className="inline-flex items-center gap-1 px-3 py-1.5 border border-slate-300 rounded hover:bg-slate-50 font-medium">
                          <Upload className="w-3.5 h-3.5" /> Attach Evidence
                        </button>
                      </form>
                    )}
                  </div>
                </div>

                {/* Decision & Escalation Panel */}
                {canWork && selected.status !== 'RESOLVED' && (
                  <form onSubmit={handleSubmitDecision} className="bg-white border border-slate-200 rounded-lg p-5 shadow-card text-xs space-y-3">
                    <div className="font-semibold text-slate-800 flex items-center gap-1.5">
                      <ShieldCheck className="w-4 h-4 text-[#084AF3]" /> Investigation Conclusion &amp; Final Report
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div>
                        <label className="block font-medium text-slate-700 mb-1">Decision Outcome</label>
                        <select value={outcome} onChange={(e) => setOutcome(e.target.value)} className="w-full px-2.5 py-1.5 border border-slate-300 rounded">
                          <option value="CONFIRMED_FRAUD">Confirmed Fraud</option>
                          <option value="LEGITIMATE_TRANSACTION">Legitimate Transaction</option>
                          <option value="INCONCLUSIVE">Inconclusive</option>
                        </select>
                      </div>
                    </div>
                    <div>
                      <label className="block font-medium text-slate-700 mb-1">Findings Summary</label>
                      <textarea rows={2} value={findingsSummary} onChange={(e) => setFindingsSummary(e.target.value)} placeholder="Summarize behavioral and evidence findings..." className="w-full px-3 py-1.5 border border-slate-300 rounded" />
                    </div>
                    <div>
                      <label className="block font-medium text-slate-700 mb-1">Final Investigation Report</label>
                      <textarea rows={2} value={finalReport} onChange={(e) => setFinalReport(e.target.value)} placeholder="Formal closure narrative for audit trail..." className="w-full px-3 py-1.5 border border-slate-300 rounded" />
                    </div>
                    <div className="flex flex-wrap justify-between gap-2 pt-2">
                      {canEscalate && (
                        <button type="button" onClick={handleEscalate} className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-amber-600 hover:bg-amber-700 text-white rounded font-medium">
                          <Scale className="w-3.5 h-3.5" /> Escalate to Compliance Officer
                        </button>
                      )}
                      <button type="submit" className="px-4 py-2 bg-[#084AF3] hover:bg-[#0F3BAC] text-white rounded font-medium">
                        Submit Final Investigation Decision
                      </button>
                    </div>
                  </form>
                )}

                {/* Timeline */}
                <div className="bg-white border border-slate-200 rounded-lg p-4 shadow-card text-xs">
                  <div className="font-semibold text-slate-800 mb-3">Case Audit Timeline</div>
                  <div className="space-y-2.5">
                    {(selected.history || []).map((h: any) => (
                      <div key={h.id} className="flex items-start gap-3 border-l-2 border-[#084AF3]/40 pl-3 py-0.5">
                        <div className="flex-1">
                          <div className="font-semibold text-slate-800">
                            {h.action.replace(/_/g, ' ')} <span className="font-normal text-slate-500">({h.from_status} → {h.to_status})</span>
                          </div>
                          <div className="text-slate-600">{h.comment}</div>
                        </div>
                        <div className="text-[11px] text-slate-400 text-right shrink-0">
                          <div>{h.actor_name}</div>
                          <div>{new Date(h.created_at).toLocaleString()}</div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

// Supports Confirmed Fraud / Legitimate / Inconclusive closure and Compliance escalation
