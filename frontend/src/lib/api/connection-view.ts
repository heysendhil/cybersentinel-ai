import type { BadgeTone } from "@/components/StatusBadge";

/** Maps a connection description's tone to the StatusBadge tone that should render it. */
export const TONE_TO_BADGE: Record<"ok" | "error", BadgeTone> = { ok: "complete", error: "error" };
