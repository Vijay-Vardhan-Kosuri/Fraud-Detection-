import React, { useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2, Download, FileSpreadsheet, Upload } from 'lucide-react';
import { api, getErrorMessage } from '../lib/api';
import { PageHeader, StatusPill } from '../components/UI';

const TARGET_FIELDS = [
  { key: 'transaction_id', label: 'Transaction ID *' },
  { key: 'customer_id', label: 'Customer ID *' },
  { key: 'amount', label: 'Amount *' },
  { key: 'timestamp', label: 'Timestamp *' },
  { key: 'currency', label: 'Currency' },
  { key: 'transaction_type', label: 'Transaction Type' },
  { key: 'payment_method', label: 'Payment Method' },
  { key: 'merchant_category', label: 'Merchant Category' },
  { key: 'origin_location', label: 'Origin Location' },
  { key: 'device_id', label: 'Device ID' },
  { key: 'ip_address', label: 'IP Address' },
  { key: 'ground_truth_label', label: 'Ground Truth Label (0/1)' },
];

export const ImportTransactionsPage: React.FC = () => {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<any>(null);
  const [mapping, setMapping] = useState<Record<string, string>>({});
  const [isSynthetic, setIsSynthetic] = useState(false);
  const [batches, setBatches] = useState<any[]>([]);
  const [loadingPreview, setLoadingPreview] = useState(false);
  const [importing, setImporting] = useState(false);
  const [importResult, setImportResult] = useState<any>(null);
  const [error, setError] = useState('');

  const loadBatches = async () => {
    try {
      const res = await api.get('/transactions/imports/');
      setBatches(res.data.results || []);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadBatches();
  }, []);

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f) return;
    setFile(f);
    setError('');
    setImportResult(null);
    setLoadingPreview(true);
    try {
      const fd = new FormData();
      fd.append('file', f);
      const res = await api.post('/transactions/records/preview_import/', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setPreview(res.data);
      setMapping(res.data.suggested_mapping || {});
    } catch (err) {
      setError(getErrorMessage(err));
      setPreview(null);
    } finally {
      setLoadingPreview(false);
    }
  };

  const handleImport = async () => {
    if (!file) return;
    setImporting(true);
    setError('');
    try {
      const fd = new FormData();
      fd.append('file', file);
      fd.append('column_mapping', JSON.stringify(mapping));
      fd.append('is_synthetic', String(isSynthetic));
      const res = await api.post('/transactions/records/import_dataset/', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setImportResult(res.data);
      setPreview(null);
      setFile(null);
      loadBatches();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setImporting(false);
    }
  };

  const downloadFile = async (endpoint: string, filename: string) => {
    const res = await api.get(endpoint, { responseType: 'blob' });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  return (
    <div>
      <PageHeader
        title="Import Transaction Datasets"
        description="Upload CSV or Excel datasets with schema validation, duplicate detection, configurable column mapping, and automated fraud scoring."
        actions={
          <>
            <button
              onClick={() => downloadFile('/transactions/records/download_template/', 'fraudguard_import_template.csv')}
              className="inline-flex items-center gap-1.5 px-3 py-2 bg-white border border-slate-300 text-slate-700 text-xs font-medium rounded-md hover:bg-slate-50"
            >
              <Download className="w-3.5 h-3.5" /> Import Template CSV
            </button>
            <button
              onClick={() => downloadFile('/transactions/records/download_sample_csv/', 'fraudguard_synthetic_transactions.csv')}
              className="inline-flex items-center gap-1.5 px-3 py-2 bg-[#EEF4FF] border border-[#084AF3]/25 text-[#084AF3] text-xs font-medium rounded-md hover:bg-[#DAE6FF]"
            >
              <FileSpreadsheet className="w-3.5 h-3.5" /> Sample Synthetic CSV
            </button>
          </>
        }
      />

      {error && (
        <div className="mb-4 p-3 rounded-md bg-red-50 border border-red-200 text-red-700 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" /> {error}
        </div>
      )}

      {importResult && (
        <div className="mb-5 p-4 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-900 text-xs space-y-1">
          <div className="font-semibold flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
            Import Completed — {importResult.file_name}
          </div>
          <p>
            Imported <strong>{importResult.imported_rows}</strong> of {importResult.total_rows} rows • Duplicates skipped:{' '}
            <strong>{importResult.duplicate_rows}</strong> • Invalid rows: <strong>{importResult.invalid_rows}</strong> • Alerts generated:{' '}
            <strong>{importResult.alerts_generated}</strong>
          </p>
        </div>
      )}

      {/* Upload Box */}
      <div className="bg-white border border-slate-200 rounded-lg p-6 shadow-card mb-6">
        <label className="flex flex-col items-center justify-center border-2 border-dashed border-slate-300 hover:border-[#084AF3] rounded-lg p-8 cursor-pointer transition-colors bg-slate-50/50">
          <Upload className="w-7 h-7 text-[#084AF3] mb-2" />
          <span className="text-sm font-semibold text-slate-800">
            {loadingPreview ? 'Validating file structure...' : file ? file.name : 'Select CSV or Excel (.xlsx) Transaction Dataset'}
          </span>
          <span className="text-xs text-slate-500 mt-1">Max 25 MB • Untrusted input sanitized automatically</span>
          <input type="file" accept=".csv,.xlsx,.xls" onChange={handleFileChange} className="hidden" />
        </label>

        {preview && (
          <div className="mt-6 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-slate-200">
              <div className="text-xs text-slate-700">
                Detected <strong>{preview.total_rows}</strong> rows across <strong>{preview.columns.length}</strong> columns ({preview.file_format})
              </div>
              <label className="inline-flex items-center gap-2 text-xs text-slate-700">
                <input type="checkbox" checked={isSynthetic} onChange={(e) => setIsSynthetic(e.target.checked)} />
                Tag imported records as synthetic demonstration data
              </label>
            </div>

            {Object.keys(preview.missing_values || {}).length > 0 && (
              <div className="p-3 rounded bg-amber-50 border border-amber-200 text-amber-800 text-xs">
                <strong>Missing Values Detected:</strong>{' '}
                {Object.entries(preview.missing_values)
                  .map(([col, cnt]) => `${col} (${cnt})`)
                  .join(', ')}
              </div>
            )}

            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-3">Configurable Column Mapping</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                {TARGET_FIELDS.map((tf) => (
                  <div key={tf.key}>
                    <label className="block text-[11px] font-medium text-slate-700 mb-1">{tf.label}</label>
                    <select
                      value={mapping[tf.key] || ''}
                      onChange={(e) => setMapping({ ...mapping, [tf.key]: e.target.value })}
                      className="w-full px-2.5 py-1.5 text-xs border border-slate-300 rounded-md"
                    >
                      <option value="">— Not Mapped —</option>
                      {preview.columns.map((col: string) => (
                        <option key={col} value={col}>
                          {col}
                        </option>
                      ))}
                    </select>
                  </div>
                ))}
              </div>
            </div>

            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">Dataset Preview (First 10 Rows)</h3>
              <div className="overflow-x-auto border border-slate-200 rounded-md">
                <table className="w-full text-[11px]">
                  <thead>
                    <tr className="bg-slate-50 border-b border-slate-200 text-left">
                      {preview.columns.slice(0, 8).map((c: string) => (
                        <th key={c} className="px-3 py-2 font-semibold text-slate-600">{c}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {preview.preview_rows.map((r: any, idx: number) => (
                      <tr key={idx}>
                        {preview.columns.slice(0, 8).map((c: string) => (
                          <td key={c} className="px-3 py-1.5 text-slate-700 truncate max-w-[160px]">{String(r[c] ?? '')}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="flex justify-end">
              <button
                onClick={handleImport}
                disabled={importing}
                className="px-5 py-2.5 bg-[#084AF3] hover:bg-[#0F3BAC] text-white text-xs font-medium rounded-md disabled:opacity-60"
              >
                {importing ? 'Validating, Importing & Running Fraud Engine...' : 'Validate & Import Dataset'}
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Import History */}
      <div className="bg-white border border-slate-200 rounded-lg p-5 shadow-card">
        <h3 className="text-sm font-semibold text-[#14161D] mb-3">Recent Import Batches</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500 text-left">
                <th className="py-2">File Name</th>
                <th className="py-2">Format</th>
                <th className="py-2 text-right">Total</th>
                <th className="py-2 text-right">Imported</th>
                <th className="py-2 text-right">Duplicates</th>
                <th className="py-2 text-right">Invalid</th>
                <th className="py-2 text-right">Alerts</th>
                <th className="py-2">Status</th>
                <th className="py-2 text-right">Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {batches.map((b) => (
                <tr key={b.id}>
                  <td className="py-2.5 font-medium text-slate-800">{b.file_name}</td>
                  <td className="py-2.5 text-slate-500">{b.file_format}</td>
                  <td className="py-2.5 text-right font-mono">{b.total_rows}</td>
                  <td className="py-2.5 text-right font-mono text-emerald-700">{b.imported_rows}</td>
                  <td className="py-2.5 text-right font-mono text-amber-700">{b.duplicate_rows}</td>
                  <td className="py-2.5 text-right font-mono text-red-600">{b.invalid_rows}</td>
                  <td className="py-2.5 text-right font-mono font-semibold">{b.alerts_generated}</td>
                  <td className="py-2.5"><StatusPill status={b.status} /></td>
                  <td className="py-2.5 text-right text-slate-500">{new Date(b.created_at).toLocaleString()}</td>
                </tr>
              ))}
              {batches.length === 0 && (
                <tr>
                  <td colSpan={9} className="py-6 text-center text-slate-500">No dataset imports recorded yet.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

// Validates CSV/Excel files via /transactions/records/preview_import/ prior to ingestion
