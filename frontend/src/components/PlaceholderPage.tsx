import { PageHeader } from "@/components/PageHeader";
import { StatusBadge } from "@/components/StatusBadge";
import type { NavItem } from "@/config/navigation";

export function PlaceholderPage({ item }: { readonly item: NavItem }) {
  return (
    <>
      <PageHeader
        title={item.label}
        subtitle={item.description}
        badge={<StatusBadge tone="planned">Planned — not implemented</StatusBadge>}
      />
      <section className="panel" aria-labelledby="placeholder-heading">
        <h2 id="placeholder-heading">Placeholder</h2>
        <p>
          This page is a placeholder. The {item.label} feature has not been built, so no data is shown here and
          nothing on this page reflects a real system.
        </p>
        <dl className="facts">
          <div>
            <dt>Planned in</dt>
            <dd>{item.plannedPhase}</dd>
          </div>
          <div>
            <dt>Current status</dt>
            <dd>Not started</dd>
          </div>
        </dl>
      </section>
    </>
  );
}
