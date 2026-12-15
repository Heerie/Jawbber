import CheckIcon from "@mui/icons-material/Check";
import ErrorOutlinedIcon from "@mui/icons-material/ErrorOutlined";
import ReplyIcon from "@mui/icons-material/Reply";
import ScheduleIcon from "@mui/icons-material/Schedule";
import Chip, { type ChipProps } from "@mui/material/Chip";

import type { Status } from "../api";

const LOOKS: Record<Status, Pick<ChipProps, "label" | "color" | "icon">> = {
  replied: { label: "Replied", color: "secondary", icon: <ReplyIcon /> },
  delivered: { label: "Delivered", color: "success", icon: <CheckIcon /> },
  sent: { label: "Sent", color: "info", icon: <ScheduleIcon /> },
  bounced: { label: "Bounced", color: "error", icon: <ErrorOutlinedIcon /> },
  new: { label: "Not emailed" },
};

export function StatusChip({ status }: { status: Status }) {
  return <Chip size="small" variant="outlined" {...LOOKS[status]} />;
}
