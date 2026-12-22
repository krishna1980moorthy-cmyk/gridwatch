import { getRiskColor, getRiskTextColor, formatScore } from '../lib/format';

export function RiskBadge({ category }: { category: string | null | undefined }) {
  const label = category || 'Unknown';
  const bg = getRiskColor(category);
  const fg = getRiskTextColor(category);
  return (
    <span
      className="inline-flex items-center rounded-[6px] px-2.5 py-1 font-mono text-[11px] font-semibold uppercase tracking-[0.05em]"
      style={{ backgroundColor: bg, color: fg }}
    >
      {label}
    </span>
  );
}

export function RiskBar({
  score,
  category,
  showScore = true,
}: {
  score: number | null | undefined;
  category?: string | null;
  showScore?: boolean;
}) {
  const hasScore = typeof score === 'number' && !Number.isNaN(score);
  const pct = hasScore ? Math.max(0, Math.min(100, score <= 1 ? score * 100 : score)) : 0;
  const color = category ? getRiskColor(category) : '#315FEA';

  return (
    <div className="flex items-center gap-2.5 min-w-[130px]">
      <div className="h-2.5 flex-1 rounded-full bg-[#EFECE3] overflow-hidden border border-[#DDDCD3]/70">
        {hasScore && (
          <div
            className="h-full rounded-full transition-all duration-300"
            style={{ width: `${pct}%`, backgroundColor: color }}
          />
        )}
      </div>
      {showScore && (
        <span className="font-mono text-[12px] font-medium text-[#202522] w-[52px] text-right tabular-nums">
          {formatScore(score, 3)}
        </span>
      )}
    </div>
  );
}
