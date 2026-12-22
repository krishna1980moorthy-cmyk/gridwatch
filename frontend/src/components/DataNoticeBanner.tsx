import { AlertTriangle, ShieldAlert } from 'lucide-react';
import type { IntegrityWarning } from '../types/api';

interface DataNoticeBannerProps {
  status?: string;
  isBlocked?: boolean;
  warnings?: Array<IntegrityWarning | string>;
  note?: string | null;
  compact?: boolean;
}

export function DataNoticeBanner({
  status,
  isBlocked,
  warnings = [],
  note,
  compact = false,
}: DataNoticeBannerProps) {
  const effectiveBlocked = isBlocked || status === 'blocked';
  const isLimited = status === 'limited';

  const normalizedWarnings: Array<{ title: string; detail?: string }> = warnings
    .map((w) => {
      if (typeof w === 'string') return { title: w };
      return {
        title: w.title || w.code || 'Notice',
        detail: w.detail,
      };
    })
    .filter((w) => Boolean(w.title || w.detail));

  if (note) {
    normalizedWarnings.unshift({ title: note });
  }

  if (!effectiveBlocked && !isLimited && normalizedWarnings.length === 0) return null;

  if (effectiveBlocked) {
    return (
      <div
        className={`rounded-[12px] border border-[#D94B49] bg-[#FFFFFF] ${
          compact ? 'p-4' : 'p-5 lg:p-6'
        }`}
        style={{ borderLeftWidth: '6px' }}
        role="alert"
      >
        <div className="flex items-start gap-3.5">
          <div
            className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-[10px] text-white"
            style={{ backgroundColor: '#D94B49' }}
          >
            <ShieldAlert className="h-5 w-5" strokeWidth={2} />
          </div>
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="gw-pill px-2 py-0.5 text-white" style={{ backgroundColor: '#D94B49' }}>
                Data Integrity Blocker
              </span>
              <span className="font-mono text-[11px] text-[#73766F]">
                HONEST REPORTING ACTIVE — NO FABRICATED METRICS
              </span>
            </div>
            {normalizedWarnings.map((w, i) => (
              <div key={i} className="mt-2">
                <div className="text-[14.5px] font-semibold text-[#202522]">{w.title}</div>
                {w.detail && <p className="mt-0.5 text-[13px] text-[#555852]">{w.detail}</p>}
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div
      className={`rounded-[12px] border border-[#DDDCD3] bg-[#FFFFFF] ${
        compact ? 'p-4' : 'p-4 lg:p-5'
      }`}
      style={{ borderLeftWidth: '5px', borderLeftColor: '#F07836' }}
      role="status"
    >
      <div className="flex items-start gap-3">
        <div
          className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-[8px] text-white"
          style={{ backgroundColor: '#F07836' }}
        >
          <AlertTriangle className="h-4 w-4" strokeWidth={2.2} />
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-mono text-[11px] font-semibold uppercase tracking-[0.06em] text-[#202522]">
              Data Integrity Status: {(status || 'notice').toUpperCase()}
            </span>
          </div>
          {normalizedWarnings.length > 0 && (
            <ul className="mt-1.5 space-y-1.5 text-[13px] text-[#555852]">
              {normalizedWarnings.map((w, i) => (
                <li key={i}>
                  <span className="font-medium text-[#202522]">{w.title}</span>
                  {w.detail && <span className="text-[#73766F]"> — {w.detail}</span>}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}
