import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import Accordion from "@mui/material/Accordion";
import AccordionDetails from "@mui/material/AccordionDetails";
import AccordionSummary from "@mui/material/AccordionSummary";
import Alert from "@mui/material/Alert";
import Button from "@mui/material/Button";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogTitle from "@mui/material/DialogTitle";
import LinearProgress from "@mui/material/LinearProgress";
import MenuItem from "@mui/material/MenuItem";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { api } from "../api";
import { useStartJob } from "../hooks";
import { EmailPreview } from "./EmailPreview";

const SIZES = [5, 10, 20, 40];
const SAMPLES = 3;
const MINUTES_PER_EMAIL = 1.4;

/** Shows every email in the next batch. Nothing is sent until the user confirms here. */
export function SendDialog({ onClose }: { onClose: () => void }) {
  const [size, setSize] = useState(20);
  const { data: drafts = [], error, isFetching } = useQuery({
    queryKey: ["drafts", size],
    queryFn: () => api.drafts(size),
    gcTime: 0,
    retry: false,
  });
  const send = useStartJob(api.send);

  const start = (count: number, sample: boolean) =>
    send.mutate(
      { contact_ids: drafts.slice(0, count).map((draft) => draft.contact_id), sample },
      { onSuccess: onClose },
    );
  const ready = drafts.length > 0 && !isFetching && !send.isPending;
  const minutes = Math.ceil(drafts.length * MINUTES_PER_EMAIL);

  return (
    <Dialog open onClose={onClose} fullWidth maxWidth="md">
      <DialogTitle>Review the next batch</DialogTitle>
      <DialogContent>
        <Stack direction="row" spacing={2} sx={{ alignItems: "center", py: 1, mb: 1 }}>
          <TextField
            select
            label="Emails"
            value={size}
            onChange={(event) => setSize(Number(event.target.value))}
            sx={{ width: 100, flexShrink: 0 }}
          >
            {SIZES.map((value) => (
              <MenuItem key={value} value={value}>
                {value}
              </MenuItem>
            ))}
          </TextField>
          {drafts.length > 0 && (
            <Typography variant="body2" color="textSecondary">
              Takes about {minutes} minutes, with a pause between emails. If an address bounces, the
              next likely one is tried. Keep this computer on.
            </Typography>
          )}
        </Stack>
        {isFetching && <LinearProgress />}
        {error && <Alert severity="warning">{error.message}</Alert>}
        {!isFetching && !error && drafts.length === 0 && (
          <Alert severity="info">
            There's nobody left to email today. Find more companies, look up their people, or come
            back tomorrow if you've reached your daily limit.
          </Alert>
        )}
        {drafts.map((draft) => (
          <Accordion
            key={draft.contact_id}
            variant="outlined"
            disableGutters
            slotProps={{ transition: { unmountOnExit: true } }}
          >
            <AccordionSummary expandIcon={<ExpandMoreIcon />}>
              <div>
                <Typography>
                  {draft.company}: {draft.recipient}
                </Typography>
                <Typography variant="body2" color="textSecondary">
                  {draft.address}
                </Typography>
              </div>
            </AccordionSummary>
            <AccordionDetails>
              <EmailPreview subject={draft.subject} body={draft.body} />
            </AccordionDetails>
          </Accordion>
        ))}
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Cancel</Button>
        <Button disabled={!ready} onClick={() => start(SAMPLES, true)}>
          Send me samples
        </Button>
        <Button variant="contained" disabled={!ready} onClick={() => start(drafts.length, false)}>
          Send {drafts.length === 1 ? "1 email" : `${drafts.length} emails`}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
