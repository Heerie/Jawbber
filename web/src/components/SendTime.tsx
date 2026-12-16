import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Collapse from "@mui/material/Collapse";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import ToggleButton from "@mui/material/ToggleButton";
import ToggleButtonGroup from "@mui/material/ToggleButtonGroup";
import Typography from "@mui/material/Typography";
import { useState } from "react";

import type { Hours } from "../api";
import { ExternalLink } from "./ExternalLink";

const MORNING: Hours = { start: "08:00", end: "11:00" };

const REASONS = [
  {
    point: "Mornings get more replies: 1.28% at 8 am, down to 0.84% by 2 pm.",
    source: "Smartlead, 850 million emails, 2026",
    url: "https://www.smartlead.ai/benchmarks/best-time-of-day-to-send-cold-email",
  },
  {
    point: "People wake up in a good mood, and it fades through the day.",
    source: "Golder & Macy, Science, 2011",
    url: "https://doi.org/10.1126/science.1202775",
  },
  {
    point: "Focus can dip in the mid-afternoon, even without lunch.",
    source: "Monk, Clinics in Sports Medicine, 2005",
    url: "https://doi.org/10.1016/j.csm.2004.12.002",
  },
  {
    point: "Weekend emails get slower, shorter replies.",
    source: "Kooti et al., 16 billion emails, 2015",
    url: "https://arxiv.org/abs/1504.00704",
  },
];

export const validHours = (hours: Hours | null) =>
  !hours || (hours.start !== "" && hours.start < hours.end);

interface SendTimeProps {
  /** Null sends right away. */
  hours: Hours | null;
  onChange: (hours: Hours | null) => void;
}

/** When a batch goes out: now, or only between certain hours on weekdays. */
export function SendTime({ hours, onChange }: SendTimeProps) {
  return (
    <Stack spacing={1}>
      <Stack direction="row" sx={{ flexWrap: "wrap", alignItems: "center", gap: 2 }}>
        <ToggleButtonGroup
          exclusive
          size="small"
          aria-label="When to send"
          value={hours ? "hours" : "now"}
          onChange={(_, choice: string | null) =>
            choice && onChange(choice === "hours" ? MORNING : null)
          }
        >
          <ToggleButton value="now">Right away</ToggleButton>
          <ToggleButton value="hours">Weekdays, between</ToggleButton>
        </ToggleButtonGroup>
        {hours && (
          <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
            <TimeField
              label="From"
              value={hours.start}
              onChange={(start) => onChange({ ...hours, start })}
            />
            <TimeField
              label="Until"
              value={hours.end}
              error={!validHours(hours)}
              onChange={(end) => onChange({ ...hours, end })}
            />
          </Stack>
        )}
      </Stack>
      <BestTimes />
    </Stack>
  );
}

interface TimeFieldProps {
  label: string;
  value: string;
  error?: boolean;
  onChange: (value: string) => void;
}

function TimeField({ label, value, error, onChange }: TimeFieldProps) {
  return (
    <TextField
      type="time"
      size="small"
      label={label}
      value={value.slice(0, 5)} // The server adds seconds.
      error={error}
      onChange={(event) => onChange(event.target.value)}
      slotProps={{ inputLabel: { shrink: true } }}
      sx={{ width: 130 }}
    />
  );
}

/** One line of advice, which opens to show the research behind it. */
function BestTimes() {
  const [open, setOpen] = useState(false);
  return (
    <div>
      <Typography variant="body2" color="textSecondary">
        Best on weekday mornings, 8 to 11: people are fresher and reply more.
        <Button
          size="small"
          aria-expanded={open}
          onClick={() => setOpen(!open)}
          endIcon={
            <ExpandMoreIcon
              sx={{ rotate: open ? "180deg" : "0deg", transition: "rotate 250ms" }}
            />
          }
          sx={{ minHeight: 28, px: 1, ml: 0.5 }}
        >
          Why
        </Button>
      </Typography>
      <Collapse in={open}>
        <Box component="ul" sx={{ m: 0, pl: 2.5, pt: 0.5 }}>
          {REASONS.map(({ point, source, url }) => (
            <Typography key={url} component="li" variant="body2" sx={{ py: 0.25 }}>
              {point} <ExternalLink href={url}>{source}</ExternalLink>
            </Typography>
          ))}
        </Box>
        <Typography variant="caption" color="textSecondary">
          Averages from sales and everyday email, not job applications.
        </Typography>
      </Collapse>
    </div>
  );
}
