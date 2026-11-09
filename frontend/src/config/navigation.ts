export type NavItem = {
  readonly slug: string;
  readonly href: string;
  readonly label: string;
  readonly description: string;
  /** Where plan.md schedules this capability. Nothing listed here is implemented yet. */
  readonly plannedPhase: string;
};

const item = (slug: string, label: string, description: string, plannedPhase: string): NavItem => ({
  slug,
  href: `/${slug}`,
  label,
  description,
  plannedPhase,
});

export const NAV_ITEMS: readonly NavItem[] = [
  item(
    "dashboard",
    "Dashboard",
    "SOC overview of alerts, incidents and pending approvals.",
    "Phase 12 — SOC Dashboard",
  ),
  item(
    "incidents",
    "Incidents",
    "Correlated incidents with lifecycle, history and status.",
    "Phase 12 — SOC Dashboard (incident data arrives in Phase 5)",
  ),
  item(
    "alerts",
    "Alerts",
    "Detection alerts with rule evidence and explained severity.",
    "Phase 12 — SOC Dashboard (alert data arrives in Phase 5)",
  ),
  item(
    "investigations",
    "Investigations",
    "AI-assisted investigations with evidence and provenance labels.",
    "Phases 7 and 12 — Investigation Agent and SOC Dashboard",
  ),
  item(
    "threat-intelligence",
    "Threat Intelligence",
    "Indicator enrichment with source, verdict and freshness.",
    "Phase 8 — Threat Intelligence Agent (a dedicated view is not yet scheduled in plan.md)",
  ),
  item(
    "analytics",
    "Analytics",
    "SOC metrics and reporting, measured from recorded data.",
    "Phase 14 — Analytics & Reporting",
  ),
  item(
    "ai-soc-analyst",
    "AI SOC Analyst",
    "Grounded, read-only Q&A about incidents, detections and knowledge.",
    "Phase 13 — AI SOC Analyst",
  ),
];

export function findNavItem(slug: string): NavItem | undefined {
  return NAV_ITEMS.find((navItem) => navItem.slug === slug);
}

/**
 * Whether a nav item should be marked `aria-current="page"` for the given pathname.
 * Pulled out of the Sidebar component so the navigation-shell logic is testable without a router.
 */
export function isActiveNavItem(item: NavItem, pathname: string | null): boolean {
  return pathname === item.href;
}
