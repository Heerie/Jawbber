import CloseIcon from "@mui/icons-material/Close";
import ExpandLessIcon from "@mui/icons-material/ExpandLess";
import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Collapse from "@mui/material/Collapse";
import IconButton from "@mui/material/IconButton";
import LinearProgress from "@mui/material/LinearProgress";
import Paper from "@mui/material/Paper";
import Slide from "@mui/material/Slide";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { api, type Job } from "../api";
import { duration, useJob } from "../hooks";
import { tone } from "../theme";

/** What Jawbber is doing, in a panel in the corner, like an upload in Google Drive. */
export function JobPanel() {
  const job = useJob();
  const [open, setOpen] = useState(false);
  const client = useQueryClient();
  const end = useMutation({
    mutationFn: api.endJob,
    onSuccess: () => client.invalidateQueries({ queryKey: ["job"] }),
  });

  return (
    <Slide direction="up" in={Boolean(job)} mountOnEnter unmountOnExit>
      <Paper
        role="status"
        aria-live="polite"
        sx={{
          position: "fixed",
          zIndex: "snackbar",
          right: { xs: 8, sm: 24 },
          bottom: { xs: 8, sm: 24 },
          width: { xs: "calc(100% - 16px)", sm: 420 },
          borderRadius: "16px",
          bgcolor: tone.surfaceHighest,
          boxShadow: "0 4px 16px rgba(0, 0, 0, 0.4)",
          overflow: "hidden",
        }}
      >
        {job && (
          <>
            <Stack direction="row" sx={{ alignItems: "center", pl: 2.5, pr: 1, pt: 1.5 }}>
              <Box sx={{ flex: 1, minWidth: 0 }}>
                <Typography variant="subtitle1">{headline(job)}</Typography>
                <Typography variant="body2" color={job.error ? "error" : "textSecondary"} noWrap>
                  {detail(job)}
                </Typography>
              </Box>
              <IconButton
                aria-label={open ? "Hide details" : "Show details"}
                onClick={() => setOpen(!open)}
              >
                {open ? <ExpandMoreIcon /> : <ExpandLessIcon />}
              </IconButton>
              {job.running ? (
                <Button color="error" onClick={() => end.mutate()} disabled={end.isPending}>
                  Stop
                </Button>
              ) : (
                <IconButton aria-label="Close" onClick={() => end.mutate()}>
                  <CloseIcon />
                </IconButton>
              )}
            </Stack>
            <Box sx={{ px: 2.5, pt: 1.5, pb: 2 }}>
              {job.running && (
                <LinearProgress
                  variant={job.total ? "determinate" : "indeterminate"}
                  value={job.total ? (100 * job.done) / job.total : 0}
                />
              )}
              <Collapse in={open}>
                <Box
                  component="ul"
                  sx={{ m: 0, mt: 1.5, p: 0, maxHeight: 200, overflowY: "auto", listStyle: "none" }}
                >
                  {job.log.toReversed().map((line, index) => (
                    <Typography
                      key={job.log.length - index}
                      component="li"
                      variant="body2"
                      color="textSecondary"
                      sx={{ py: 0.25 }}
                    >
                      {line}
                    </Typography>
                  ))}
                </Box>
              </Collapse>
            </Box>
          </>
        )}
      </Paper>
    </Slide>
  );
}

function headline({ label, running, done, total, error }: Job): string {
  const progress = total ? ` ${done} of ${total}` : "";
  if (running) return `${label}${progress}`;
  return error ? `${label}: stopped` : `${label}: done`;
}

/** The countdown while sending, otherwise the latest thing that happened. */
function detail(job: Job): string {
  if (job.error) return job.error;
  if (job.running && job.cooldown > 0) {
    const next = `Next in ${clock(job.cooldown)}`;
    return job.seconds_left ? `${next} · ${duration(job.seconds_left)} left` : next;
  }
  return job.log.at(-1) ?? "Starting";
}

function clock(seconds: number): string {
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}
