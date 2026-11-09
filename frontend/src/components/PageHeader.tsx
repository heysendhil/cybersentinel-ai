import type { ReactNode } from "react";

type PageHeaderProps = {
  readonly title: string;
  readonly subtitle?: string;
  readonly badge?: ReactNode;
};

export function PageHeader({ title, subtitle, badge }: PageHeaderProps) {
  return (
    <header className="page-header">
      <div className="page-header-row">
        <h1>{title}</h1>
        {badge}
      </div>
      {subtitle ? <p className="subtitle">{subtitle}</p> : null}
    </header>
  );
}
