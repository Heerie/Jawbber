import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Card from "@mui/material/Card";
import CardContent from "@mui/material/CardContent";
import LinearProgress from "@mui/material/LinearProgress";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { api, type Job } from "../api";
import { useJob } from "../hooks";

/** What Jawbber is doing right now, or how the last thing went. */
export function JobCard() {
  const job = useJob();
  const client = useQueryClient();
  const end = useMutation({
    mutationFn: api.endJob,
    onSuccess: () => client.invalidateQueries({ queryKey: ["job"] }),
  });
  if (!job) return null;

  return (
    <Card aria-live="polite">
      <CardContent>
        <Stack direction="row" sx={{ alignItems: "center", justifyContent: "space-between" }}>
          <Typography variant="subtitle1">{headline(job)}</Typography>
          <Button
            color={job.running ? "error" : "primary"}
            loading={end.isPending}
            onClick={() => end.mutate()}
          >
            {job.running ? "Stop" : "Dismiss"}
          </Button>
        </Stack>
        {job.running && (
          <LinearProgress
            sx={{ my: 1 }}
            variant={job.total ? "determinate" : "indeterminate"}
            value={job.total && (100 * job.done) / job.total}
          />
        )}
        {job.error && <Alert severity="error">{job.error}</Alert>}
        <Box component="ul" sx={{ m: 0, p: 0, maxHeight: 120, overflowY: "auto" }}>
          {job.log.toReversed().map((line, index) => (
            <Typography
              key={job.log.length - index}
              component="li"
              variant="body2"
              color="textSecondary"
              sx={{ listStyle: "none" }}
            >
              {line}
            </Typography>
          ))}
        </Box>
      </CardContent>
    </Card>
  );
}

function headline({ label, running, done, total }: Job): string {
  const progress = total ? ` (${done} of ${total})` : "";
  return running ? `${label}${progress}` : `${label}: finished${progress}`;
}
