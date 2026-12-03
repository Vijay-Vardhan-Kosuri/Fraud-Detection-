import React, { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../lib/api';
import { LoadingState, PageHeader, RiskBadge, formatINR } from '../components/UI';

export const RiskAnalysisPage: React.FC = () => {
  const [txs, setTxs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get('/transactions/records/?ordering=-fraud_risk_score&page_size=25')
      .then((res) => setTxs(res.data.results || []))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState message="Analyzing multi-detector risk attributions..." />;

  const chartData = txs.slice(0, 12).map((t) => ({
    tx: t.transaction_id.slice(-7),
    rule: t.risk_assessment?.rule_score || 0,
    iso: t.risk_assessment?.isolation_forest_score || 0,
    rf: (t.risk_assessment?.random_forest_prob || 0) * 100,
    xgb: (t.risk_assessment?.xgboost_prob || 0) * 100,
    overall: t.fraud_risk_score,
  }));

  return (
    <div>
      <PageHeader
        title="Explainable Risk Scoring Analysis"
        description="Inspect how Rule Engine, Isolation Forest, Random Forest, and XGBoost combine into calibrated 0–100 risk scores."
      />

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 mb-5">
        {[
          { band: '0–29', label: 'Low Risk', desc: 'Aligns with customer baseline', cls: 'border-emerald-200 bg-emerald-50/40 text-emerald-900' },
          { band: '30–59', label: 'Medium Risk', desc: 'Monitor / Soft review alert', cls: 'border-amber-200 bg-amber-50/40 text-amber-900' },
          { band: '60–79', label: 'High Risk', desc: 'Analyst investigation required', cls: 'border-orange-200 bg-orange-50/40 text-orange-900' },
          { band: '80–100', label: 'Critical Risk', desc: 'Immediate escalation & block', cls: 'border-red-200 bg-red-50/40 text-red-900' },
        ].map((b) => (
          <div key={b.band} className={`p-3.5 rounded-lg border ${b.cls}`}>
            <div className="text-xs font-mono font-bold">{b.band}</div>
            <div className="text-sm font-semibold mt-0.5">{b.label}</div>
            <div className="text-[11px] opacity-80 mt-0.5">{b.desc}</div>
          </div>
        ))}
      </div>

      <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-card mb-5">
        <h3 className="text-sm font-semibold text-[#14161D] mb-1">Detector Signal Breakdown (Top Risk Transactions)</h3>
        <p className="text-xs text-slate-500 mb-4">Comparing component scores (0–100 scale) before calibrated aggregation</p>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="tx" tick={{ fontSize: 10 }} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="rule" name="Rule Engine" fill="#012371" />
              <Bar dataKey="iso" name="Isolation Forest" fill="#4175FC" />
              <Bar dataKey="rf" name="Random Forest %" fill="#059669" />
              <Bar dataKey="xgb" name="XGBoost %" fill="#D97706" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="space-y-3">
        {txs.slice(0, 10).map((t) => (
          <div key={t.id} className="bg-white border border-slate-200 rounded-lg p-4 shadow-card text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-slate-100">
              <div className="flex items-center gap-3">
                <span className="font-mono font-bold text-slate-900">{t.transaction_id}</span>
                <span className="text-slate-600">{t.customer_code} • {t.origin_location}</span>
                <span className="font-mono font-semibold text-slate-900">{formatINR(t.amount, t.currency)}</span>
              </div>
              <RiskBadge level={t.risk_level} score={t.fraud_risk_score} />
            </div>
            <p className="text-slate-700 mt-2">{t.risk_assessment?.explanation_text}</p>
          </div>
        ))}
      </div>
    </div>
  );
};

// Compares Rule Engine, Isolation Forest, Random Forest, and XGBoost detector outputs
