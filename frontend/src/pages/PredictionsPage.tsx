import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Brain, Download, Play, RefreshCw } from 'lucide-react';
import { api, downloadCsvFromRows } from '../lib/api';
import { formatNumber } from '../lib/format';
import type { PredictResponse } from '../types/api';
import { DataNoticeBanner } from '../components/DataNoticeBanner';
import { EmptyState, LoadingPanel } from '../components/EmptyState';
import { PageHeader } from '../components/PageHeader';
import { RiskBadge, RiskBar } from '../components/RiskBadge';

export function PredictionsPage() {
  const [data, setData] = useState<PredictResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runPrediction = useCallback(async (isInitial: boolean) => {
    if (isInitial) setLoading(true);
    else setRunning(true);
    setError(null);
    try {
      const res = await api.predict();
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Prediction endpoint failed.');
    } finally {
      setLoading(false);
      setRunning(false);
    }
  }, []);

  useEffect(() => {
    runPrediction(true);
  }, [runPrediction]);

  const handleDownload = () => {
    if (!data?.predictions?.length) return;
    downloadCsvFromRows(
      'gridwatch_predictions.csv',
      data.predictions as unknown as Array<Record<string, unknown>>,
    );
  };

  return (
    <div className="space-y-6">
      <PageHeader
        index="05"
        eyebrow="AI Predictions & Scoring"
        title="Batch Scoring"
        description="Trigger the real FastAPI prediction endpoint to score or reload verified candidate transformers and export ranked results."
        accent="#315FEA"
        actions={
          <>
            <button
              type="button"
              disabled={running}
              onClick={() => runPrediction(false)}
              className="inline-flex items-center gap-2 rounded-[10px] px-4 py-2.5 text-[13px] font-medium text-white cursor-pointer disabled:opacity-60 hover:opacity-90"
              style={{ backgroundColor: '#315FEA' }}
            >
              {running ? (
                <RefreshCw className="h-4 w-4 animate-spin" />
              ) : (
                <Play className="h-4 w-4" />
              )}
              {running ? 'Running…' : 'Run Prediction'}
            </button>
            <button
              type="button"
              disabled={!data?.predictions?.length}
              onClick={handleDownload}
              className="inline-flex items-center gap-2 rounded-[10px] border border-[#DDDCD3] bg-white px-4 py-2.5 text-[13px] font-medium text-[#202522] disabled:opacity-40 cursor-pointer hover:bg-[#EFECE3]"
            >
              <Download className="h-4 w-4" />
              Download CSV
            </button>
          </>
        }
      />

      {loading && <LoadingPanel label="Loading scored candidates…" />}

      {!loading && error && (
        <EmptyState
          title="Prediction service unavailable"
          description={error}
          variant="error"
          onRetry={() => runPrediction(true)}
        />
      )}

      {!loading && !error && data && (
        <>
          {data.message && (
            <DataNoticeBanner
              status={data.status === 'blocked' ? 'blocked' : 'limited'}
              note={data.message}
            />
          )}

          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
            <div className="gw-card p-5 flex items-center justify-between">
              <div>
                <div className="font-mono text-[10.5px] uppercase tracking-[0.08em] text-[#73766F]">
                  Candidates / Scored
                </div>
                <div className="mt-1.5 text-[28px] font-semibold font-mono text-[#202522]">
                  {formatNumber(data.scored_count ?? data.predictions.length)} /{' '}
                  {formatNumber(data.candidate_count)}
                </div>
              </div>
              <div
                className="h-10 w-10 rounded-[10px] flex items-center justify-center text-white"
                style={{ backgroundColor: '#315FEA' }}
              >
                <Brain className="h-5 w-5" />
              </div>
            </div>

            <div className="gw-card p-5">
              <div className="font-mono text-[10.5px] uppercase tracking-[0.08em] text-[#73766F]">
                High Risk
              </div>
              <div className="mt-1.5 text-[28px] font-semibold font-mono text-[#F07836]">
                {formatNumber(data.high_risk_count)}
              </div>
            </div>

            <div className="gw-card p-5">
              <div className="font-mono text-[10.5px] uppercase tracking-[0.08em] text-[#73766F]">
                Medium Risk
              </div>
              <div className="mt-1.5 text-[28px] font-semibold font-mono text-[#202522]">
                {formatNumber(data.medium_risk_count)}
              </div>
            </div>

            <div className="gw-card p-5">
              <div className="font-mono text-[10.5px] uppercase tracking-[0.08em] text-[#73766F]">
                Low Risk
              </div>
              <div className="mt-1.5 text-[28px] font-semibold font-mono text-[#27966B]">
                {formatNumber(data.low_risk_count)}
              </div>
            </div>
          </div>

          {!data.predictions || data.predictions.length === 0 ? (
            <EmptyState
              title="No predictions generated"
              description={
                data.message || 'No scored prediction rows were returned by POST /api/predict.'
              }
              variant={data.status === 'blocked' ? 'blocked' : 'empty'}
              onRetry={() => runPrediction(false)}
            />
          ) : (
            <div className="gw-card-lg overflow-hidden">
              <div className="px-6 py-4 border-b border-[#DDDCD3] bg-[#F7F5EF]/60 flex items-center justify-between">
                <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
                  Ranked Prediction Output ({data.predictions.length} rows) • Source:{' '}
                  {data.source || 'backend'}
                </span>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="bg-[#F7F5EF] border-b border-[#DDDCD3] font-mono text-[10.5px] uppercase tracking-[0.08em] text-[#73766F]">
                      <th className="py-3 px-5">Rank</th>
                      <th className="py-3 px-5">Transformer ID</th>
                      <th className="py-3 px-5">Risk Category</th>
                      <th className="py-3 px-5 min-w-[200px]">Risk Score</th>
                      <th className="py-3 px-5">Notifications</th>
                      <th className="py-3 px-5">Failures</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#DDDCD3] text-[13.5px]">
                    {data.predictions.map((row, idx) => (
                      <tr key={row.transformer_id} className="hover:bg-[#F7F5EF]/60">
                        <td className="py-3 px-5 font-mono text-[12px] text-[#73766F]">
                          #{row.rank ?? idx + 1}
                        </td>
                        <td className="py-3 px-5">
                          <Link
                            to={`/transformers/${encodeURIComponent(row.transformer_id)}`}
                            className="font-mono font-semibold text-[#315FEA] hover:underline"
                          >
                            {row.transformer_id}
                          </Link>
                        </td>
                        <td className="py-3 px-5">
                          <RiskBadge category={row.risk_category} />
                        </td>
                        <td className="py-3 px-5">
                          <RiskBar score={row.risk_score} category={row.risk_category} />
                        </td>
                        <td className="py-3 px-5 font-mono text-[#555852]">
                          {formatNumber(row.notification_count)}
                        </td>
                        <td className="py-3 px-5 font-mono text-[#555852]">
                          {formatNumber(row.failure_count)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
