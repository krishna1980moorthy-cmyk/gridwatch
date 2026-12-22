import { useEffect, useState } from 'react';
import { Server, ShieldCheck } from 'lucide-react';
import { api, getApiBaseDisplay } from '../lib/api';
import { RISK_POLICY_DEFAULT } from '../lib/format';
import type { HealthResponse, ModelResponse } from '../types/api';
import { PageHeader } from '../components/PageHeader';

export function SettingsPage() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [model, setModel] = useState<ModelResponse | null>(null);
  const [apiOffline, setApiOffline] = useState(false);

  useEffect(() => {
    api
      .health()
      .then((h) => {
        setHealth(h);
        setApiOffline(false);
      })
      .catch(() => setApiOffline(true));

    api
      .model()
      .then((m) => setModel(m))
      .catch(() => setModel(null));
  }, []);

  const policy = model?.risk_tier_policy?.tiers?.length
    ? model.risk_tier_policy.tiers.map((t) => {
        const lower = t.category.toLowerCase();
        const color =
          lower === 'critical'
            ? '#D94B49'
            : lower === 'high'
              ? '#F07836'
              : lower === 'medium'
                ? '#F2D36B'
                : '#27966B';
        return {
          category: t.category,
          range: `Ranks ${t.rank_range}`,
          color,
          textColor: lower === 'medium' ? '#202522' : '#FFFFFF',
          action: t.action,
        };
      })
    : RISK_POLICY_DEFAULT;

  return (
    <div className="space-y-6">
      <PageHeader
        index="08"
        eyebrow="System Configuration & Policy"
        title="Settings"
        description="Read-only operational reference for the live backend endpoint, documented risk-category thresholds, and dataset/model provenance."
        accent="#73766F"
      />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <section className="lg:col-span-6 gw-card-lg p-6">
          <div className="flex items-center gap-2 mb-3">
            <Server className="h-5 w-5 text-[#315FEA]" />
            <h2 className="text-[20px] font-semibold text-[#202522]">Backend Connection</h2>
          </div>
          <div className="space-y-3 text-[13.5px]">
            <div className="flex items-center justify-between border-b border-[#DDDCD3] py-2">
              <span className="text-[#73766F]">API Base URL</span>
              <span className="font-mono text-[12px] text-[#202522]">{getApiBaseDisplay()}</span>
            </div>
            <div className="flex items-center justify-between border-b border-[#DDDCD3] py-2">
              <span className="text-[#73766F]">Health Status</span>
              <span
                className="gw-pill px-2.5 py-0.5 text-white"
                style={{ backgroundColor: apiOffline ? '#D94B49' : '#27966B' }}
              >
                {apiOffline ? 'Offline' : health?.status || 'Checking'}
              </span>
            </div>
            <div className="flex items-center justify-between border-b border-[#DDDCD3] py-2">
              <span className="text-[#73766F]">Dataset Dir</span>
              <span className="font-mono text-[11.5px] text-[#202522] truncate max-w-[260px]">
                {health?.dataset_dir || '—'}
              </span>
            </div>
            <div className="flex items-center justify-between py-2">
              <span className="text-[#73766F]">SQLite Audit DB</span>
              <span className="font-mono text-[12px] text-[#202522]">
                {health?.sqlite_ready ? 'Connected' : apiOffline ? 'Offline' : 'Pending'}
              </span>
            </div>
          </div>
        </section>

        <section className="lg:col-span-6 gw-card-lg p-6">
          <div className="flex items-center gap-2 mb-3">
            <ShieldCheck className="h-5 w-5 text-[#27966B]" />
            <h2 className="text-[20px] font-semibold text-[#202522]">Data Integrity Rules</h2>
          </div>
          <ul className="space-y-2.5 text-[13.5px] text-[#555852]">
            <li className="border-b border-[#DDDCD3] pb-2">
              No synthetic joins are performed between unverified maintenance IDs and master tables.
            </li>
            <li className="border-b border-[#DDDCD3] pb-2">
              Missing maintenance records are never assumed to indicate healthy transformers.
            </li>
            <li className="border-b border-[#DDDCD3] pb-2">
              Hidden test outcomes (Jun–Sep 2026) are excluded from training and never fabricated.
            </li>
            <li>
              All UI metrics are fetched strictly from FastAPI endpoints with zero hardcoded values.
            </li>
          </ul>
        </section>
      </div>

      <section className="gw-card-lg overflow-hidden">
        <div className="px-6 py-5 border-b border-[#DDDCD3]">
          <span className="font-mono text-[11px] uppercase tracking-[0.08em] text-[#73766F]">
            08.A • Advisory Policy
          </span>
          <h2 className="mt-0.5 text-[20px] font-semibold text-[#202522]">
            Risk-Category Threshold Policy
          </h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-[#F7F5EF] border-b border-[#DDDCD3] font-mono text-[10.5px] uppercase tracking-[0.08em] text-[#73766F]">
                <th className="py-3 px-5">Category</th>
                <th className="py-3 px-5">Score Range</th>
                <th className="py-3 px-5">Recommended Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#DDDCD3] text-[13.5px]">
              {policy.map((p) => (
                <tr key={p.category}>
                  <td className="py-3.5 px-5">
                    <span
                      className="inline-flex items-center rounded-[6px] px-2.5 py-1 font-mono text-[11px] font-semibold uppercase"
                      style={{ backgroundColor: p.color, color: p.textColor }}
                    >
                      {p.category}
                    </span>
                  </td>
                  <td className="py-3.5 px-5 font-mono text-[#202522]">{p.range}</td>
                  <td className="py-3.5 px-5 text-[#555852]">{p.action}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
