import Button from "@mui/material/Button";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogContentText from "@mui/material/DialogContentText";
import DialogTitle from "@mui/material/DialogTitle";
import Grid from "@mui/material/Grid";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useMutation } from "@tanstack/react-query";
import { useState } from "react";

import { api } from "../api";
import { useBusy, useSettings, useStartJob } from "../hooks";
import { EmailPreview } from "./EmailPreview";
import { SendTime, validHours } from "./SendTime";

/** Email someone the user knows by name. Jawbber works out the likely addresses. */
export function RecruiterDialog({ role, onClose }: { role: string; onClose: () => void }) {
  const [recruiter, setRecruiter] = useState({ name: "", company: "", role, domain: "" });
  const draft = useMutation({ mutationFn: api.addRecruiter });
  const send = useStartJob(api.send);
  const busy = useBusy("mail") || send.isPending;
  const [hours, setHours] = useState(useSettings().data?.settings.send_window ?? null);

  const field = (name: keyof typeof recruiter) => ({
    value: recruiter[name],
    onChange: (event: { target: { value: string } }) => {
      draft.reset();
      setRecruiter({ ...recruiter, [name]: event.target.value });
    },
  });
  const email = draft.data;
  const contact_ids = email ? [email.contact_id] : [];

  return (
    <Dialog open onClose={onClose} fullWidth maxWidth="sm">
      <DialogTitle>Email a recruiter</DialogTitle>
      <DialogContent>
        <DialogContentText variant="body2" sx={{ mb: 2.5 }}>
          Know a name but not the address? Jawbber tries the likely addresses one at a time, until
          one doesn't bounce.
        </DialogContentText>
        <Grid
          container
          spacing={2}
          component="form"
          id="recruiter"
          onSubmit={(event) => {
            event.preventDefault();
            draft.mutate(recruiter);
          }}
        >
          <Grid size={{ xs: 12, sm: 6 }}>
            <TextField label="Full name" required {...field("name")} />
          </Grid>
          <Grid size={{ xs: 12, sm: 6 }}>
            <TextField label="Company" required {...field("company")} />
          </Grid>
          <Grid size={{ xs: 12, sm: 6 }}>
            <TextField label="Role you're applying for" required {...field("role")} />
          </Grid>
          <Grid size={{ xs: 12, sm: 6 }}>
            <TextField
              label="Email domain"
              placeholder="Claude looks it up if empty"
              slotProps={{ inputLabel: { shrink: true } }}
              {...field("domain")}
            />
          </Grid>
        </Grid>
        {email && (
          <Stack spacing={2} sx={{ mt: 3 }}>
            <Typography variant="body2" color="textSecondary">
              First try: {email.address}
            </Typography>
            <EmailPreview subject={email.subject} body={email.body} />
            <SendTime hours={hours} onChange={setHours} />
          </Stack>
        )}
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2.5 }}>
        <Button onClick={onClose}>Cancel</Button>
        {email ? (
          <>
            <Button disabled={busy} onClick={() => send.mutate({ contact_ids, sample: true })}>
              Send me a sample
            </Button>
            <Button
              variant="contained"
              disabled={busy || !validHours(hours)}
              onClick={() => send.mutate({ contact_ids, window: hours }, { onSuccess: onClose })}
            >
              {hours ? "Schedule" : "Send"}
            </Button>
          </>
        ) : (
          <Button variant="contained" type="submit" form="recruiter" loading={draft.isPending}>
            Draft the email
          </Button>
        )}
      </DialogActions>
    </Dialog>
  );
}
