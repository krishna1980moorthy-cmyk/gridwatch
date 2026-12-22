import React, { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, FileSpreadsheet, RefreshCw, Upload, XCircle } from 'lucide-react';
import { api } from '../lib/api';
import { formatDateTime, formatNumber } from '../lib/format';
import type { AuditLogItem, DataSummaryResponse, DataUploadResponse } from '../types/api';
import { DataNoticeBanner } from '../components/DataNoticeBanner';
import { EmptyState, LoadingPanel } from '../components/EmptyState';
import { PageHeader } from '../components/PageHeader';

export function DataManagementPage() {
  const [summary, setSummary] = useState<DataSummaryResponse | null>(null);
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState<DataUploadResponse | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [s, a] = await Promise.all([api.dataSummary(), api.auditLogs(50)]);
      setSummary(s);
      setLogs(Array.isArray(a) ? a : []);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load data summary.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setUploadError(null);
    setUploadResult(null);
    try {
      const res = await api.uploadData(file);
      setUploadResult(res);
      await load();
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : 'Schema validation upload failed.');
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        index="07"
        eyebrow="Data Governance & Quality"
        title="Dataset Registry"
        description="Upload CSV or Parquet files for non-destructive schema validation, inspect verified file quality reports, and review the SQLite audit trail."
        accent="#F07836"
        actions={
          <button
            type="button"
            onClick={load}
            className="inline-flex items-center gap-2 rounded-[10px] border border-[#DDDCD3] bg-white px-4 py-2 text-[13px] font-medium text-[#202522] hover:bg-[#EFECE3] cursor-pointer"
          >
            <RefreshCw className="h-4 w-4" />
            Refresh
          </button>
        }
      />

      <section className="gw-card-lg p-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
              07.A • Non-Destructive Validator
            </span>
            <h2 className="mt-1 text-[20px] font-semibold text-[#202522]">
              Upload CSV / Parquet for Schema Validation
            </h2>
            <p className="mt-1 text-[13.5px] text-[#73766F]">
              Validates columns, null counts, and duplicates without overwriting{' '}
              <code className="text-[12px] bg-[#F7F5EF] px-1.5 py-0.5 rounded border border-[#DDDCD3]">
                D:\odisha_energy_dataset\statement_4\
              </code>
            </p>
          </div>
          <label
            className={`inline-flex items-center gap-2 rounded-[10px] px-5 py-2.5 text-[13.5px] font-medium text-white cursor-pointer shrink-0 ${
              uploading ? 'opacity-60' : 'hover:opacity-90'
            }`}
            style={{ backgroundColor: '#F07836' }}
          >
            <Upload className="h-4 w-4" />
            {uploading ? 'Validating…' : 'Select CSV / Parquet'}
            <input
              type="file"
              accept=".csv,.parquet"
              onChange={handleFileChange}
              disabled={uploading}
              className="hidden"
            />
          </label>
        </div>

        {uploadError && (
          <div className="mt-4 rounded-[10px] border border-[#D94B49] bg-[#F7F5EF] px-4 py-3 text-[13px] flex items-center gap-2.5">
            <XCircle className="h-4 w-4 text-[#D94B49] shrink-0" />
            {uploadError}
          </div>
        )}

        {uploadResult && (
          <div className="mt-5 rounded-[12px] border border-[#DDDCD3] bg-[#F7F5EF] p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-5 w-5 text-[#27966B]" />
                <span className="font-mono text-[13px] font-semibold text-[#202522]">
                  {uploadResult.filename || 'Uploaded file'}
                </span>
              </div>
              <span
                className="gw-pill px-2.5 py-1 text-white"
                style={{
                  backgroundColor: uploadResult.schema_valid === false ? '#D94B49' : '#27966B',
                }}
              >
                {uploadResult.dataset_overwritten === false ? 'Safe • Read-Only Check' : 'Validated'}
              </span>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-[12.5px] font-mono">
              <div className="bg-white rounded-[8px] border border-[#DDDCD3] p-3">
                <div className="text-[#73766F] text-[10.5px] uppercase">Rows</div>
                <div className="mt-1 font-semibold text-[#202522]">{formatNumber(uploadResult.rows)}</div>
              </div>
              <div className="bg-white rounded-[8px] border border-[#DDDCD3] p-3">
                <div className="text-[#73766F] text-[10.5px] uppercase">Columns</div>
                <div className="mt-1 font-semibold text-[#202522]">{formatNumber(uploadResult.columns)}</div>
              </div>
              <div className="bg-white rounded-[8px] border border-[#DDDCD3] p-3">
                <div className="text-[#73766F] text-[10.5px] uppercase">Duplicates</div>
                <div className="mt-1 font-semibold text-[#202522]">{formatNumber(uploadResult.duplicate_rows)}</div>
              </div>
              <div className="bg-white rounded-[8px] border border-[#DDDCD3] p-3">
                <div className="text-[#73766F] text-[10.5px] uppercase">Missing Cols</div>
                <div className="mt-1 font-semibold text-[#202522]">
                  {uploadResult.missing_columns?.length ?? 0}
                </div>
              </div>
            </div>
            {uploadResult.preview && uploadResult.preview.length > 0 && (
              <div className="overflow-x-auto bg-white rounded-[8px] border border-[#DDDCD3]">
                <table className="w-full text-left border-collapse text-[12px] font-mono">
                  <thead>
                    <tr className="bg-[#EFECE3] border-b border-[#DDDCD3]">
                      {Object.keys(uploadResult.preview[0]).map((col) => (
                        <th key={col} className="py-2 px-3 text-[#202522] whitespace-nowrap">
                          {col}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#DDDCD3]">
                    {uploadResult.preview.slice(0, 5).map((r, i) => (
                      <tr key={i}>
                        {Object.values(r).map((val, j) => (
                          <td key={j} className="py-2 px-3 text-[#555852] whitespace-nowrap">
                            {val === null || val === undefined ? '—' : String(val)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </section>

      {loading && <LoadingPanel label="Loading data quality reports & audit logs…" />}

      {!loading && error && (
        <EmptyState
          title="Unable to load data registry"
          description={error}
          variant="error"
          onRetry={load}
        />
      )}

      {!loading && !error && summary && (
        <>
          <DataNoticeBanner
            status={summary.data_integrity_status}
            warnings={summary.data_integrity_warnings}
          />

          <section className="gw-card-lg overflow-hidden">
            <div className="px-6 py-5 border-b border-[#DDDCD3] flex flex-wrap items-center justify-between gap-2">
              <div>
                <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                  07.B • Source Inventory
                </span>
                <h2 className="mt-0.5 text-[20px] font-semibold text-[#202522]">
                  Verified Dataset Tables
                </h2>
              </div>
              {summary.dataset_dir && (
                <span className="font-mono text-[11px] text-[#73766F] bg-[#F7F5EF] px-2.5 py-1 rounded border border-[#DDDCD3]">
                  {summary.dataset_dir}
                </span>
              )}
            </div>
            {summary.tables && summary.tables.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="bg-[#F7F5EF] border-b border-[#DDDCD3] font-mono text-[10.5px] uppercase tracking-[0.08em] text-[#73766F]">
                      {Object.keys(summary.tables[0]).map((k) => (
                        <th key={k} className="py-3 px-4 whitespace-nowrap">
                          {k.replace(/_/g, ' ')}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#DDDCD3] text-[13px]">
                    {summary.tables.map((t, i) => (
                      <tr key={i} className="hover:bg-[#F7F5EF]/60">
                        {Object.entries(t).map(([k, v], j) => (
                          <td key={k} className="py-3 px-4 font-mono whitespace-nowrap">
                            {j === 0 ? (
                              <span className="inline-flex items-center gap-2 font-medium text-[#202522]">
                                <FileSpreadsheet className="h-4 w-4 text-[#315FEA] shrink-0" />
                                {String(v ?? '—')}
                              </span>
                            ) : v === null || v === undefined ? (
                              '—'
                            ) : typeof v === 'object' ? (
                              JSON.stringify(v)
                            ) : (
                              String(v)
                            )}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="p-8 text-center text-[13.5px] text-[#73766F]">
                No dataset table summaries returned.
              </div>
            )}
          </section>

          <section className="gw-card-lg overflow-hidden">
            <div className="px-6 py-5 border-b border-[#DDDCD3]">
              <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                07.C • SQLite Audit Trail
              </span>
              <h2 className="mt-0.5 text-[20px] font-semibold text-[#202522]">
                Recent System & Inspection Logs
              </h2>
            </div>
            {logs.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-[13px]">
                  <thead>
                    <tr className="bg-[#F7F5EF] border-b border-[#DDDCD3] font-mono text-[10.5px] uppercase tracking-[0.08em] text-[#73766F]">
                      <th className="py-3 px-5">Timestamp</th>
                      <th className="py-3 px-5">Action</th>
                      <th className="py-3 px-5">Entity</th>
                      <th className="py-3 px-5">Actor</th>
                      <th className="py-3 px-5">Details</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#DDDCD3]">
                    {logs.map((log, i) => (
                      <tr key={log.id ?? i} className="hover:bg-[#F7F5EF]/60">
                        <td className="py-3 px-5 font-mono text-[12px] text-[#73766F] whitespace-nowrap">
                          {formatDateTime(log.created_at)}
                        </td>
                        <td className="py-3 px-5 font-mono font-medium text-[#202522]">
                          {log.action}
                        </td>
                        <td className="py-3 px-5 font-mono text-[12px] text-[#315FEA]">
                          {[log.entity_type, log.entity_id].filter(Boolean).join(':') || '—'}
                        </td>
                        <td className="py-3 px-5 font-mono text-[12px] text-[#73766F]">
                          {log.actor || '—'}
                        </td>
                        <td className="py-3 px-5 text-[#555852]">
                          {typeof log.details === 'object' && log.details !== null
                            ? JSON.stringify(log.details)
                            : log.details || '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="p-8 text-center text-[13.5px] text-[#73766F]">
                No audit log entries recorded yet.
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
