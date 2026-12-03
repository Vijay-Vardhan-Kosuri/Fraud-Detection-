import React, { useEffect, useState } from 'react';
import { Plus, Power, Save } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api, getErrorMessage } from '../lib/api';
import { LoadingState, Modal, PageHeader, StatusPill } from '../components/UI';

export const RulesPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const canEditGlobal = hasPermission('rules.manage_global');
  const canEditInst = hasPermission('rules.manage_institution');
  const canEdit = canEditGlobal || canEditInst;

  const [rules, setRules] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState<any>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [error, setError] = useState('');
  const [newRule, setNewRule] = useState({
    name: '',
    rule_type: 'HIGH_AMOUNT_RATIO',
    description: '',
    threshold_value: 4.0,
    severity: 'HIGH',
    weight_points: 25,
    is_enabled: true,
  });

  const loadRules = async () => {
    setLoading(true);
    try {
      const res = await api.get('/detection/rules/?page_size=100');
      setRules(res.data.results || []);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRules();
  }, []);

  const toggleRule = async (rule: any) => {
    setError('');
    try {
      await api.patch(`/detection/rules/${rule.id}/`, { is_enabled: !rule.is_enabled });
      loadRules();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const saveEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await api.patch(`/detection/rules/${editing.id}/`, {
        threshold_value: Number(editing.threshold_value),
        weight_points: Number(editing.weight_points),
        severity: editing.severity,
        description: editing.description,
      });
      setEditing(null);
      loadRules();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await api.post('/detection/rules/', newRule);
      setCreateOpen(false);
      loadRules();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div>
      <PageHeader
        title="Configurable Fraud Detection Rules"
        description="Manage deterministic behavioral rules and institutional risk thresholds within Super Admin compliance bounds."
        actions={
          canEdit && (
            <button
              onClick={() => setCreateOpen(true)}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-[#084AF3] hover:bg-[#0F3BAC] text-white text-xs font-medium rounded-md"
            >
              <Plus className="w-4 h-4" /> Add Institution Rule
            </button>
          )
        }
      />

      {error && <div className="mb-4 p-3 rounded bg-red-50 border border-red-200 text-red-700 text-xs">{error}</div>}

      {loading ? (
        <LoadingState />
      ) : (
        <div className="bg-white border border-slate-200 rounded-lg shadow-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-slate-600 text-left">
                  <th className="px-4 py-3 font-semibold">Rule Name</th>
                  <th className="px-4 py-3 font-semibold">Scope</th>
                  <th className="px-4 py-3 font-semibold">Type</th>
                  <th className="px-4 py-3 font-semibold text-right">Threshold</th>
                  <th className="px-4 py-3 font-semibold text-right">Weight</th>
                  <th className="px-4 py-3 font-semibold">Severity</th>
                  <th className="px-4 py-3 font-semibold">Status</th>
                  {canEdit && <th className="px-4 py-3 font-semibold text-right">Controls</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rules.map((r) => {
                  const isGlobal = !r.institution;
                  const rowEditable = canEditGlobal || (!isGlobal && canEditInst);
                  return (
                    <tr key={r.id} className="hover:bg-slate-50/70">
                      <td className="px-4 py-3">
                        <div className="font-semibold text-slate-900">{r.name}</div>
                        <div className="text-[11px] text-slate-500 max-w-md">{r.description}</div>
                      </td>
                      <td className="px-4 py-3 text-slate-700">{r.institution_name}</td>
                      <td className="px-4 py-3 font-mono text-[11px] text-slate-600">{r.rule_type}</td>
                      <td className="px-4 py-3 text-right font-mono font-semibold">
                        {r.threshold_value}
                        <div className="text-[10px] text-slate-400 font-normal">
                          [{r.min_global_limit}–{r.max_global_limit}]
                        </div>
                      </td>
                      <td className="px-4 py-3 text-right font-mono">{r.weight_points} pts</td>
                      <td className="px-4 py-3"><StatusPill status={r.severity} /></td>
                      <td className="px-4 py-3">
                        <StatusPill status={r.is_enabled ? 'ACTIVE' : 'SUSPENDED'} />
                      </td>
                      {canEdit && (
                        <td className="px-4 py-3 text-right space-x-2">
                          {rowEditable ? (
                            <>
                              <button onClick={() => setEditing({ ...r })} className="px-2.5 py-1 border border-slate-200 rounded hover:border-[#084AF3] hover:text-[#084AF3]">
                                Configure
                              </button>
                              <button
                                onClick={() => toggleRule(r)}
                                className="inline-flex items-center gap-1 px-2 py-1 border border-slate-200 rounded hover:bg-slate-100"
                                title="Toggle rule"
                              >
                                <Power className="w-3.5 h-3.5" />
                              </button>
                            </>
                          ) : (
                            <span className="text-[11px] text-slate-400">Global Lock</span>
                          )}
                        </td>
                      )}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <Modal open={!!editing} onClose={() => setEditing(null)} title={`Configure Rule — ${editing?.name || ''}`}>
        {editing && (
          <form onSubmit={saveEdit} className="space-y-3 text-xs">
            <div>
              <label className="block font-medium text-slate-700 mb-1">
                Threshold Value (Allowed bounds: {editing.min_global_limit} – {editing.max_global_limit})
              </label>
              <input
                type="number"
                step="0.1"
                value={editing.threshold_value}
                onChange={(e) => setEditing({ ...editing, threshold_value: e.target.value })}
                className="w-full px-3 py-1.5 border border-slate-300 rounded font-mono"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block font-medium text-slate-700 mb-1">Weight Points</label>
                <input
                  type="number"
                  step="1"
                  value={editing.weight_points}
                  onChange={(e) => setEditing({ ...editing, weight_points: e.target.value })}
                  className="w-full px-3 py-1.5 border border-slate-300 rounded font-mono"
                />
              </div>
              <div>
                <label className="block font-medium text-slate-700 mb-1">Severity</label>
                <select value={editing.severity} onChange={(e) => setEditing({ ...editing, severity: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded">
                  <option value="LOW">LOW</option>
                  <option value="MEDIUM">MEDIUM</option>
                  <option value="HIGH">HIGH</option>
                  <option value="CRITICAL">CRITICAL</option>
                </select>
              </div>
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Description</label>
              <textarea rows={2} value={editing.description} onChange={(e) => setEditing({ ...editing, description: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded" />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setEditing(null)} className="px-3 py-1.5 border border-slate-300 rounded">Cancel</button>
              <button type="submit" className="inline-flex items-center gap-1.5 px-4 py-1.5 bg-[#084AF3] text-white rounded font-medium">
                <Save className="w-3.5 h-3.5" /> Save Changes
              </button>
            </div>
          </form>
        )}
      </Modal>

      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Create Fraud Detection Rule">
        <form onSubmit={handleCreate} className="space-y-3 text-xs">
          <div>
            <label className="block font-medium text-slate-700 mb-1">Rule Name</label>
            <input required value={newRule.name} onChange={(e) => setNewRule({ ...newRule, name: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block font-medium text-slate-700 mb-1">Rule Condition Type</label>
              <select value={newRule.rule_type} onChange={(e) => setNewRule({ ...newRule, rule_type: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded">
                <option value="HIGH_AMOUNT_RATIO">Amount Exceeds Baseline Ratio</option>
                <option value="HIGH_VELOCITY">High Burst Velocity (1h)</option>
                <option value="UNUSUAL_LOCATION">Unusual Geographic Location</option>
                <option value="SUDDEN_SPENDING_SPIKE">Sudden Spending Z-Score Spike</option>
                <option value="MULTIPLE_FAILED_ATTEMPTS">Multiple Failed Attempts</option>
                <option value="UNUSUAL_DEVICE_OR_IP">Unrecognized Device / IP</option>
                <option value="OFF_HOURS_HIGH_VALUE">Off-Hours High Value</option>
              </select>
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Severity</label>
              <select value={newRule.severity} onChange={(e) => setNewRule({ ...newRule, severity: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded">
                <option value="MEDIUM">MEDIUM</option>
                <option value="HIGH">HIGH</option>
                <option value="CRITICAL">CRITICAL</option>
              </select>
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Threshold Value</label>
              <input type="number" step="0.1" value={newRule.threshold_value} onChange={(e) => setNewRule({ ...newRule, threshold_value: Number(e.target.value) })} className="w-full px-3 py-1.5 border border-slate-300 rounded font-mono" />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Weight Points</label>
              <input type="number" value={newRule.weight_points} onChange={(e) => setNewRule({ ...newRule, weight_points: Number(e.target.value) })} className="w-full px-3 py-1.5 border border-slate-300 rounded font-mono" />
            </div>
          </div>
          <div>
            <label className="block font-medium text-slate-700 mb-1">Description</label>
            <textarea required rows={2} value={newRule.description} onChange={(e) => setNewRule({ ...newRule, description: e.target.value })} className="w-full px-3 py-1.5 border border-slate-300 rounded" />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setCreateOpen(false)} className="px-3 py-1.5 border border-slate-300 rounded">Cancel</button>
            <button type="submit" className="px-4 py-1.5 bg-[#084AF3] text-white rounded font-medium">Create Rule</button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

// Enforces visual Global Lock for non-Super-Admin users on global platform rules
