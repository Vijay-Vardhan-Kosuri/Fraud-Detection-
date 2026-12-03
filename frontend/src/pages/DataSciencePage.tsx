import React, { useEffect, useState } from 'react';
import { Cpu, Play, Power, Save } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useAuth } from '../context/AuthContext';
import { api, getErrorMessage } from '../lib/api';
import { LoadingState, PageHeader, StatusPill } from '../components/UI';

const MODEL_LABELS: Record<string, string> = {
  RULE_ENGINE: 'Rule-Based Engine',
  ISOLATION_FOREST: 'Isolation Forest',
  RANDOM_FOREST: 'Random Forest',
  XGBOOST: 'XGBoost',
  COMBINED_ENSEMBLE: 'Combined Ensemble',
};

export const DataSciencePage: React.FC<{ tab?: 'analytics' | 'comparison' | 'configuration' | 'history' }> = ({
  tab = 'analytics',
}) => {
  const { hasPermission } = useAuth();
  const canConfigure = hasPermission('models.configure');

  const [summary, setSummary] = useState<any>(null);
  const [runs, setRuns] = useState<any[]>([]);
  const [selectedModel, setSelectedModel] = useState('XGBOOST');
  const [splitTab, setSplitTab] = useState<'test' | 'validation' | 'train'>('test');
  const [loading, setLoading] = useState(true);
  const [training, setTraining] = useState(false);
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  const loadData = async () => {
    setLoading(true);
    try {
      const [sumRes, runRes] = await Promise.all([
        api.get('/detection/models/summary/'),
        api.get('/detection/models/training_runs/'),
      ]);
      setSummary(sumRes.data);
      setRuns(runRes.data || []);
    } catch (e) {
      setErr(getErrorMessage(e));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleTrain = async () => {
    setTraining(true);
    setMsg('');
    setErr('');
    try {
      await api.post('/detection/models/train/', {});
      setMsg('Models re-trained using stratified 70/15/15 split (SMOTE applied strictly to training split).');
      await loadData();
    } catch (e) {
      setErr(getErrorMessage(e));
    } finally {
      setTraining(false);
    }
  };

  const toggleModelConfig = async (cfg: any) => {
    try {
      await api.post(`/detection/model-configs/${cfg.id}/toggle_active/`);
      loadData();
    } catch (e) {
      setErr(getErrorMessage(e));
    }
  };

  const saveWeights = async (cfg: any) => {
    try {
      await api.patch(`/detection/model-configs/${cfg.id}/`, {
        aggregation_weights: cfg.aggregation_weights,
        use_smote: cfg.use_smote,
      });
      setMsg(`Updated ${cfg.name} configuration.`);
      loadData();
    } catch (e) {
      setErr(getErrorMessage(e));
    }
  };

  if (loading) return <LoadingState message="Loading ML evaluation artifacts..." />;

  const dsStatus = summary?.dataset_status || {};
  const modelResults = summary?.model_results || {};
  const currentModelObj = modelResults[selectedModel] || {};
  const activeEval = currentModelObj[splitTab] || currentModelObj.test;

  const comparisonRows = Object.entries(modelResults).map(([mType, obj]: [string, any]) => {
    const t = obj?.test;
    return {
      model: MODEL_LABELS[mType] || mType,
      modelKey: mType,
      precision: t?.precision ?? null,
      recall: t?.recall ?? null,
      f1_score: t?.f1_score ?? null,
      roc_auc: t?.roc_auc ?? null,
      pr_auc: t?.pr_auc ?? null,
      fpr: t?.false_positive_rate ?? null,
      fnr: t?.false_negative_rate ?? null,
      accuracy: t?.accuracy ?? null,
    };
  });

  return (
    <div>
      <PageHeader
        title="Data Science & ML Model Analytics"
        description="Leakage-free stratified evaluation (Train / Validation / Test), ROC & PR curves, confusion matrices, and SHAP explainability."
        actions={
          canConfigure && (
            <button
              onClick={handleTrain}
              disabled={training}
              className="inline-flex items-center gap-1.5 px-4 py-2 bg-[#084AF3] hover:bg-[#0F3BAC] text-white text-xs font-medium rounded-md disabled:opacity-60"
            >
              <Play className="w-3.5 h-3.5" /> {training ? 'Training Models...' : 'Train & Evaluate All Models'}
            </button>
          )
        }
      />

      {msg && <div className="mb-4 p-3 rounded bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs">{msg}</div>}
      {err && <div className="mb-4 p-3 rounded bg-red-50 border border-red-200 text-red-700 text-xs">{err}</div>}

      {/* Dataset Status Banner */}
      <div className="bg-white border border-slate-200 rounded-lg p-4 mb-5 shadow-card flex flex-wrap items-center justify-between gap-4 text-xs">
        <div className="flex flex-wrap gap-6">
          <div>
            <span className="text-slate-500">Total Transactions</span>
            <div className="font-mono font-bold text-slate-900 text-sm">{dsStatus.total_transactions}</div>
          </div>
          <div>
            <span className="text-slate-500">Labeled Records</span>
            <div className="font-mono font-bold text-slate-900 text-sm">
              {dsStatus.labeled_transactions} ({dsStatus.labeled_fraud_count} Fraud / {dsStatus.labeled_legit_count} Legit)
            </div>
          </div>
          <div>
            <span className="text-slate-500">Live High/Critical Flag Rate</span>
            <div className="font-mono font-bold text-[#084AF3] text-sm">{dsStatus.live_flag_rate}%</div>
          </div>
        </div>
        {!dsStatus.has_supervised_training_data && (
          <span className="px-3 py-1 rounded bg-amber-50 border border-amber-200 text-amber-800 font-medium">
            Supervised models (Random Forest, XGBoost) require labeled training data
          </span>
        )}
      </div>

      {tab === 'analytics' && (
        <div className="space-y-5">
          {/* Model & Split Selector */}
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap gap-1.5">
              {Object.keys(MODEL_LABELS).map((k) => (
                <button
                  key={k}
                  onClick={() => setSelectedModel(k)}
                  className={`px-3 py-1.5 rounded-md text-xs font-medium border ${
                    selectedModel === k
                      ? 'bg-[#012371] text-white border-[#012371]'
                      : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
                  }`}
                >
                  {MODEL_LABELS[k]}
                </button>
              ))}
            </div>
            <div className="flex gap-1 bg-white border border-slate-200 p-0.5 rounded-md text-xs">
              {(['test', 'validation', 'train'] as const).map((sp) => (
                <button
                  key={sp}
                  onClick={() => setSplitTab(sp)}
                  className={`px-3 py-1 rounded capitalize ${splitTab === sp ? 'bg-[#EEF4FF] text-[#084AF3] font-semibold' : 'text-slate-600'}`}
                >
                  {sp} Split
                </button>
              ))}
            </div>
          </div>

          {!activeEval ? (
            <div className="bg-white border border-slate-200 rounded-lg p-8 text-center text-xs text-slate-500">
              No evaluation metrics recorded for {MODEL_LABELS[selectedModel]} ({splitTab} split). Supervised models only report metrics when labeled training data is available.
            </div>
          ) : (
            <>
              <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
                {[
                  { label: 'PR-AUC', val: activeEval.pr_auc?.toFixed(4) ?? 'N/A' },
                  { label: 'ROC-AUC', val: activeEval.roc_auc?.toFixed(4) ?? 'N/A' },
                  { label: 'Precision', val: activeEval.precision?.toFixed(4) ?? 'N/A' },
                  { label: 'Recall', val: activeEval.recall?.toFixed(4) ?? 'N/A' },
                  { label: 'F1-Score', val: activeEval.f1_score?.toFixed(4) ?? 'N/A' },
                  { label: 'FPR', val: activeEval.false_positive_rate?.toFixed(4) ?? 'N/A' },
                  { label: 'FNR', val: activeEval.false_negative_rate?.toFixed(4) ?? 'N/A' },
                ].map((m) => (
                  <div key={m.label} className="bg-white border border-slate-200 rounded-lg p-3.5 shadow-card">
                    <div className="text-[11px] font-medium text-slate-500">{m.label}</div>
                    <div className="text-lg font-mono font-bold text-[#14161D] mt-1">{m.val}</div>
                  </div>
                ))}
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
                {/* Confusion Matrix */}
                <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-card text-xs">
                  <h3 className="text-sm font-semibold text-[#14161D] mb-1">Confusion Matrix ({activeEval.split_type})</h3>
                  <p className="text-slate-500 mb-4">Samples: {activeEval.sample_count} • Accuracy: {(activeEval.accuracy * 100).toFixed(2)}%</p>
                  <div className="grid grid-cols-2 gap-2.5 text-center">
                    <div className="p-4 rounded bg-emerald-50 border border-emerald-200">
                      <div className="text-[11px] text-emerald-700 font-medium">True Negative (TN)</div>
                      <div className="text-xl font-mono font-bold text-emerald-900 mt-1">{activeEval.confusion_matrix?.tn ?? 0}</div>
                    </div>
                    <div className="p-4 rounded bg-amber-50 border border-amber-200">
                      <div className="text-[11px] text-amber-700 font-medium">False Positive (FP)</div>
                      <div className="text-xl font-mono font-bold text-amber-900 mt-1">{activeEval.confusion_matrix?.fp ?? 0}</div>
                    </div>
                    <div className="p-4 rounded bg-red-50 border border-red-200">
                      <div className="text-[11px] text-red-700 font-medium">False Negative (FN)</div>
                      <div className="text-xl font-mono font-bold text-red-900 mt-1">{activeEval.confusion_matrix?.fn ?? 0}</div>
                    </div>
                    <div className="p-4 rounded bg-blue-50 border border-blue-200">
                      <div className="text-[11px] text-[#012371] font-medium">True Positive (TP)</div>
                      <div className="text-xl font-mono font-bold text-[#012371] mt-1">{activeEval.confusion_matrix?.tp ?? 0}</div>
                    </div>
                  </div>
                </div>

                {/* ROC Curve */}
                <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-card">
                  <h3 className="text-sm font-semibold text-[#14161D] mb-1">ROC Curve</h3>
                  <p className="text-xs text-slate-500 mb-3">True Positive Rate vs False Positive Rate</p>
                  <div className="h-52">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={activeEval.roc_curve || []}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                        <XAxis dataKey="fpr" type="number" domain={[0, 1]} tick={{ fontSize: 10 }} />
                        <YAxis domain={[0, 1]} tick={{ fontSize: 10 }} />
                        <Tooltip />
                        <Line type="monotone" dataKey="tpr" name="TPR" stroke="#084AF3" strokeWidth={2} dot={false} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                {/* PR Curve */}
                <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-card">
                  <h3 className="text-sm font-semibold text-[#14161D] mb-1">Precision-Recall Curve</h3>
                  <p className="text-xs text-slate-500 mb-3">Imbalanced fraud detection focus</p>
                  <div className="h-52">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={activeEval.pr_curve || []}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                        <XAxis dataKey="recall" type="number" domain={[0, 1]} tick={{ fontSize: 10 }} />
                        <YAxis domain={[0, 1]} tick={{ fontSize: 10 }} />
                        <Tooltip />
                        <Line type="monotone" dataKey="precision" name="Precision" stroke="#012371" strokeWidth={2} dot={false} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>

              {(activeEval.feature_importance?.length > 0 || activeEval.shap_summary?.length > 0) && (
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                  {activeEval.feature_importance?.length > 0 && (
                    <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-card">
                      <h3 className="text-sm font-semibold text-[#14161D] mb-3">Feature Importance</h3>
                      <div className="h-60">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={activeEval.feature_importance.slice(0, 8)} layout="vertical">
                            <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                            <XAxis type="number" tick={{ fontSize: 10 }} />
                            <YAxis dataKey="feature" type="category" width={130} tick={{ fontSize: 10 }} />
                            <Tooltip />
                            <Bar dataKey="importance" fill="#084AF3" radius={[0, 3, 3, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  )}
                  {activeEval.shap_summary?.length > 0 && (
                    <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-card">
                      <h3 className="text-sm font-semibold text-[#14161D] mb-3">SHAP Mean |Impact| Summary</h3>
                      <div className="h-60">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={activeEval.shap_summary.slice(0, 8)} layout="vertical">
                            <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                            <XAxis type="number" tick={{ fontSize: 10 }} />
                            <YAxis dataKey="feature" type="category" width={130} tick={{ fontSize: 10 }} />
                            <Tooltip />
                            <Bar dataKey="mean_abs_shap" fill="#012371" radius={[0, 3, 3, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  )}
                </div>
              )}
            </>
          )}
        </div>
      )}

      {tab === 'comparison' && (
        <div className="space-y-5">
          <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-card">
            <h3 className="text-sm font-semibold text-[#14161D] mb-4">Held-Out Test Set Benchmark Comparison</h3>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={comparisonRows.filter((r) => r.f1_score !== null)}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="model" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 1]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="precision" name="Precision" fill="#084AF3" />
                  <Bar dataKey="recall" name="Recall" fill="#059669" />
                  <Bar dataKey="f1_score" name="F1-Score" fill="#012371" />
                  <Bar dataKey="pr_auc" name="PR-AUC" fill="#D97706" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="bg-white border border-slate-200 rounded-lg shadow-card overflow-hidden">
            <table className="w-full text-xs">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-slate-600 text-left">
                  <th className="px-4 py-3">Detector / Model</th>
                  <th className="px-4 py-3 text-right">Precision</th>
                  <th className="px-4 py-3 text-right">Recall</th>
                  <th className="px-4 py-3 text-right">F1-Score</th>
                  <th className="px-4 py-3 text-right">PR-AUC</th>
                  <th className="px-4 py-3 text-right">ROC-AUC</th>
                  <th className="px-4 py-3 text-right">FPR</th>
                  <th className="px-4 py-3 text-right">FNR</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-mono">
                {comparisonRows.map((r) => (
                  <tr key={r.modelKey}>
                    <td className="px-4 py-3 font-sans font-semibold text-slate-900">{r.model}</td>
                    <td className="px-4 py-3 text-right">{r.precision?.toFixed(4) ?? '—'}</td>
                    <td className="px-4 py-3 text-right">{r.recall?.toFixed(4) ?? '—'}</td>
                    <td className="px-4 py-3 text-right font-bold text-[#084AF3]">{r.f1_score?.toFixed(4) ?? '—'}</td>
                    <td className="px-4 py-3 text-right">{r.pr_auc?.toFixed(4) ?? '—'}</td>
                    <td className="px-4 py-3 text-right">{r.roc_auc?.toFixed(4) ?? '—'}</td>
                    <td className="px-4 py-3 text-right">{r.fpr?.toFixed(4) ?? '—'}</td>
                    <td className="px-4 py-3 text-right">{r.fnr?.toFixed(4) ?? '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'configuration' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5 text-xs">
          {(summary?.configurations || []).map((cfg: any) => (
            <div key={cfg.id} className="bg-white border border-slate-200 rounded-lg p-5 shadow-card space-y-3">
              <div className="flex items-center justify-between">
                <div>
                  <div className="font-semibold text-sm text-[#14161D]">{cfg.name}</div>
                  <div className="text-[11px] font-mono text-slate-500">{cfg.model_type}</div>
                </div>
                <div className="flex items-center gap-2">
                  <StatusPill status={cfg.is_active ? 'ACTIVE' : 'SUSPENDED'} />
                  {canConfigure && (
                    <button onClick={() => toggleModelConfig(cfg)} className="p-1.5 border border-slate-200 rounded hover:bg-slate-50">
                      <Power className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              </div>
              <div className="text-slate-600">
                Requires Labeled Data: <strong>{cfg.requires_labeled_data ? 'Yes (Supervised)' : 'No'}</strong> • SMOTE on Train Split:{' '}
                <strong>{cfg.use_smote ? 'Enabled' : 'Disabled'}</strong>
              </div>
              {cfg.model_type === 'COMBINED_ENSEMBLE' && (
                <div className="space-y-2 pt-2 border-t border-slate-100">
                  <div className="font-semibold text-slate-700">Aggregation Weights ({cfg.aggregation_method})</div>
                  <div className="grid grid-cols-2 gap-2">
                    {Object.entries(cfg.aggregation_weights || {}).map(([k, v]) => (
                      <div key={k}>
                        <label className="block text-[11px] text-slate-500">{k}</label>
                        <input
                          type="number"
                          step="0.05"
                          value={String(v)}
                          onChange={(e) => {
                            cfg.aggregation_weights[k] = parseFloat(e.target.value);
                            setSummary({ ...summary });
                          }}
                          className="w-full px-2.5 py-1 border border-slate-300 rounded font-mono"
                        />
                      </div>
                    ))}
                  </div>
                  {canConfigure && (
                    <button onClick={() => saveWeights(cfg)} className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-[#084AF3] text-white rounded font-medium mt-2">
                      <Save className="w-3.5 h-3.5" /> Save Aggregation Weights
                    </button>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {tab === 'history' && (
        <div className="bg-white border border-slate-200 rounded-lg shadow-card overflow-hidden">
          <table className="w-full text-xs">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-slate-600 text-left">
                <th className="px-4 py-3">Model</th>
                <th className="px-4 py-3">Version</th>
                <th className="px-4 py-3">Strategy</th>
                <th className="px-4 py-3 text-right">Dataset / Labeled</th>
                <th className="px-4 py-3">SMOTE</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {runs.map((r) => (
                <tr key={r.id}>
                  <td className="px-4 py-3 font-semibold text-slate-800 flex items-center gap-1.5"><Cpu className="w-3.5 h-3.5 text-[#084AF3]" /> {r.model_type}</td>
                  <td className="px-4 py-3 font-mono">{r.model_version}</td>
                  <td className="px-4 py-3 text-slate-600">{r.split_strategy}</td>
                  <td className="px-4 py-3 text-right font-mono">{r.dataset_size} / {r.labeled_count} ({r.fraud_count} fraud)</td>
                  <td className="px-4 py-3">{r.smote_applied_on_train_only ? 'Train Only' : 'No'}</td>
                  <td className="px-4 py-3"><StatusPill status={r.status} /></td>
                  <td className="px-4 py-3 text-right text-slate-500">{new Date(r.created_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

// Hosts Analytics, Benchmark Comparison, Model Configuration, and Training History tabs
