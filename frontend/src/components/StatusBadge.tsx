export type BadgeTone = "complete" | "planned" | "neutral" | "error";

type StatusBadgeProps = {
  readonly tone: BadgeTone;
  readonly children: string;
};

export function StatusBadge({ tone, children }: StatusBadgeProps) {
  return <span className={`badge badge-${tone}`}>{children}</span>;
}
