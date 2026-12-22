import React from 'react';

interface PageHeaderProps {
  index: string;
  eyebrow: string;
  title: string;
  description?: string;
  accent?: string;
  actions?: React.ReactNode;
  hero?: boolean;
}

export function PageHeader({
  index,
  eyebrow,
  title,
  description,
  accent = '#315FEA',
  actions,
  hero = false,
}: PageHeaderProps) {
  return (
    <header className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-4 pb-6 border-b border-[#DDDCD3]">
      <div className="min-w-0">
        <div className="flex items-center gap-2.5 mb-2.5">
          <span
            className="inline-flex items-center rounded-[6px] px-2 py-0.5 font-mono text-[11px] font-semibold text-white"
            style={{ backgroundColor: accent }}
          >
            {index}
          </span>
          <span className="font-mono text-[11px] uppercase tracking-[0.09em] text-[#73766F]">
            {eyebrow}
          </span>
        </div>
        <h1 className={hero ? 'gw-heading-hero text-[#202522]' : 'gw-heading-page text-[#202522]'}>
          {title}
        </h1>
        {description && (
          <p className="mt-2.5 max-w-[680px] text-[15px] leading-relaxed text-[#73766F]">
            {description}
          </p>
        )}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2.5 shrink-0">{actions}</div>}
    </header>
  );
}
