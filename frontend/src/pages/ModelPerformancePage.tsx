import { useCallback, useEffect, useState } from 'react';
import { Lock, RefreshCw } from 'lucide-react';
import { api } from '../lib/api';
import { formatNumber, formatScore } from '../lib/format';
import type { ModelResponse } from '../types/api';
import { DataNoticeBanner } from '../components/DataNoticeBanner';
import { EmptyState, LoadingPanel } from '../components/EmptyState';
import { PageHeader } from '../components/PageHeader';

export function ModelPerformancePage() {
  const [data, setData] = useState<ModelResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.model();
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load model metadata.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const vm = data?.validation_metrics ?? {};
  const comparison = data?.algorithm_comparison ?? [];
  const hiddenStatus =
    typeof data?.hidden_test_status === 'string'
      ? { status: data.hidden_test_status, message: '' }
      : data?.hidden_test_status;

  return (
    <div className="space-y-6">
      <PageHeader
        index="06"
        eyebrow="Model Performance & Evaluation"
        title="Validation Ledger"
        description="Algorithm benchmarks, validation metrics, and metadata — explicitly separated from the unlabelled hidden test period."
        accent="#27966B"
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

      {loading && <LoadingPanel label="Loading model metadata & benchmarks…" />}

      {!loading && error && (
        <EmptyState
          title="Model endpoint unavailable"
          description={error}
          variant="error"
          onRetry={load}
        />
      )}

      {!loading && !error && data && (
        <>
          {!data.model_available && (
            <DataNoticeBanner
              status="limited"
              note={
                data.problem_framing ||
                'No serialized best model artifact is currently loaded. Validation benchmarks will appear once training completes.'
              }
            />
          )}

          <section className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div
              className="lg:col-span-7 rounded-[16px] p-6 text-white"
              style={{ backgroundColor: '#27966B' }}
            >
              <span className="gw-pill px-2 py-0.5 bg-white/20 text-white">
                Validation Set — Verified Labels
              </span>
              <h2 className="mt-3 text-[28px] font-semibold leading-tight">
                {data.selected_model || (data.model_available ? 'Selected Model' : 'No Model Selected')}
              </h2>
              {data.problem_framing && (
                <p className="mt-1.5 text-[13.5px] text-white/85">{data.problem_framing}</p>
              )}
              <div className="mt-5 grid grid-cols-2 sm:grid-cols-4 gap-4 border-t border-white/25 pt-4">
                <div>
                  <div className="font-mono text-[10.5px] uppercase text-white/75">Avg Precision</div>
                  <div className="mt-1 font-mono text-[22px] font-semibold">
                    {formatScore(
                      typeof vm.average_precision === 'number'
                        ? vm.average_precision
                        : typeof vm.validation_average_precision === 'number'
                          ? vm.validation_average_precision
                          : null,
                      4,
                    )}
                  </div>
                </div>
                <div>
                  <div className="font-mono text-[10.5px] uppercase text-white/75">ROC-AUC</div>
                  <div className="mt-1 font-mono text-[22px] font-semibold">
                    {formatScore(typeof vm.roc_auc === 'number' ? vm.roc_auc : null, 4)}
                  </div>
                </div>
                <div>
                  <div className="font-mono text-[10.5px] uppercase text-white/75">Precision@20</div>
                  <div className="mt-1 font-mono text-[22px] font-semibold">
                    {formatScore(
                      typeof vm.precision_at_20 === 'number' ? vm.precision_at_20 : null,
                      3,
                    )}
                  </div>
                </div>
                <div>
                  <div className="font-mono text-[10.5px] uppercase text-white/75">Recall@50</div>
                  <div className="mt-1 font-mono text-[22px] font-semibold">
                    {formatScore(
                      typeof vm.recall_at_50 === 'number' ? vm.recall_at_50 : null,
                      3,
                    )}
                  </div>
                </div>
              </div>
            </div>

            <div className="lg:col-span-5 rounded-[16px] p-6 border border-[#DDDCD3] bg-[#FFFFFF] flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between">
                  <span className="gw-pill px-2 py-0.5 bg-[#EFECE3] text-[#202522]">
                    Hidden Test Set
                  </span>
                  <Lock className="h-4 w-4 text-[#73766F]" />
                </div>
                <h3 className="mt-3 text-[20px] font-semibold text-[#202522]">
                  {hiddenStatus?.status || 'Labels Withheld (No Leakage)'}
                </h3>
                <p className="mt-2 text-[13.5px] leading-relaxed text-[#73766F]">
                  {hiddenStatus?.message ||
                    'Hidden test outcomes (Jun–Sep 2026) are not supplied and are never fabricated or inferred for evaluation.'}
                </p>
              </div>
              <div className="mt-4 pt-3 border-t border-[#DDDCD3] flex items-center justify-between font-mono text-[11.5px] text-[#73766F]">
                <span>Features: {formatNumber(data.feature_count)}</span>
                <span>
                  Tier Policy:{' '}
                  {data.risk_tier_policy?.policy_type === 'rank_based'
                    ? `Rank-based (${data.risk_tier_policy.critical_max_rank}/${data.risk_tier_policy.high_max_rank}/${data.risk_tier_policy.medium_max_rank})`
                    : '—'}
                </span>
              </div>
            </div>
          </section>

          <section className="gw-card-lg overflow-hidden">
            <div className="px-6 py-5 border-b border-[#DDDCD3]">
              <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                06.A • Cross-Algorithm Evaluation
              </span>
              <h2 className="mt-0.5 text-[20px] font-semibold text-[#202522]">
                Algorithm Comparison Table
              </h2>
            </div>
            {comparison.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="bg-[#F7F5EF] border-b border-[#DDDCD3] font-mono text-[10.5px] uppercase tracking-[0.08em] text-[#73766F]">
                      {Object.keys(comparison[0]).map((k) => (
                        <th key={k} className="py-3 px-4 whitespace-nowrap">
                          {k.replace(/_/g, ' ')}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#DDDCD3] text-[13px]">
                    {comparison.map((row, idx) => (
                      <tr key={idx} className="hover:bg-[#F7F5EF]/50">
                        {Object.entries(row).map(([k, v]) => (
                          <td key={k} className="py-3 px-4 font-mono whitespace-nowrap">
                            {typeof v === 'number'
                              ? v.toFixed(4)
                              : v === null || v === undefined
                                ? '—'
                                : String(v)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="p-8 text-center text-[13.5px] text-[#73766F]">
                No trained algorithm comparison rows are currently available.
              </div>
            )}
          </section>

          <section className="gw-card-lg p-6">
            <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
              06.B • Serialized Artifact Details
            </span>
            <h2 className="mt-1 text-[20px] font-semibold text-[#202522] mb-3">
              Model Metadata JSON
            </h2>
            {data.metadata && Object.keys(data.metadata).length > 0 ? (
              <pre className="rounded-[10px] border border-[#DDDCD3] bg-[#F7F5EF] p-4 font-mono text-[11.5px] text-[#202522] overflow-auto max-h-[300px]">
                {JSON.stringify(data.metadata, null, 2)}
              </pre>
            ) : (
              <p className="text-[13.5px] text-[#73766F]">
                No serialized model metadata JSON found.
              </p>
            )}
          </section>
        </>
      )}
    </div>
  );
}
