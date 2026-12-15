import Chip from "@mui/material/Chip";

import type { Status } from "../api";
import { tone } from "../theme";

const LOOKS: Record<Status, { label: string; color: string }> = {
  replied: { label: "Replied", color: tone.purple },
  delivered: { label: "Delivered", color: tone.green },
  sent: { label: "Sent", color: tone.primary },
  bounced: { label: "Bounced", color: tone.red },
  new: { label: "Not emailed", color: tone.textVariant },
};

/** Tonal, so the colour reads as a state, and the label always says it in words. */
export function StatusChip({ status }: { status: Status }) {
  const { label, color } = LOOKS[status];
  return (
    <Chip
      size="small"
      label={label}
      sx={{
        color,
        bgcolor: status === "new" ? "transparent" : `color-mix(in srgb, ${color} 14%, transparent)`,
        border: status === "new" ? `1px solid ${tone.outlineVariant}` : "none",
      }}
    />
  );
}
