import Button from "@mui/material/Button";
import Grid from "@mui/material/Grid";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import { useMutation } from "@tanstack/react-query";
import { useState } from "react";

import { api, type Draft } from "../api";
import { EmailPreview } from "../components/EmailPreview";
import { Section } from "../components/Section";
import { useBusy, useDashboard, useStartJob } from "../hooks";

const EMPTY = { name: "", company: "", role: "", domain: "" };

export function RecruiterPage() {
  const dashboard = useDashboard();
  // Start from the role the user searched for first, which they can change.
  return dashboard ? <RecruiterForm role={dashboard.last_search?.roles[0] ?? ""} /> : null;
}

function RecruiterForm({ role }: { role: string }) {
  const [recruiter, setRecruiter] = useState({ ...EMPTY, role });
  const draft = useMutation({ mutationFn: api.addRecruiter });

  const field = (name: keyof typeof EMPTY) => ({
    value: recruiter[name],
    onChange: (event: { target: { value: string } }) =>
      setRecruiter({ ...recruiter, [name]: event.target.value }),
  });
  const startOver = () => {
    draft.reset();
    setRecruiter({ ...EMPTY, role });
  };

  return (
    <>
      <Section
        title="Email a recruiter"
        description={
          "Know a name but not the address? Jawbber works out the likely ones and tries them " +
          "one at a time, until one doesn't bounce."
        }
      >
        <Grid
          container
          spacing={2}
          component="form"
          onSubmit={(event) => {
            event.preventDefault();
            draft.mutate(recruiter);
          }}
        >
          <Grid size={{ xs: 12, sm: 6, md: 3 }}>
            <TextField label="Full name" required {...field("name")} />
          </Grid>
          <Grid size={{ xs: 12, sm: 6, md: 3 }}>
            <TextField label="Company" required {...field("company")} />
          </Grid>
          <Grid size={{ xs: 12, sm: 6, md: 3 }}>
            <TextField label="Role you're applying for" required {...field("role")} />
          </Grid>
          <Grid size={{ xs: 12, sm: 6, md: 3 }}>
            <TextField
              label="Email domain"
              placeholder="example.com"
              helperText="Leave empty and Claude will look it up."
              {...field("domain")}
            />
          </Grid>
          <Grid size={12}>
            <Button type="submit" variant="contained" loading={draft.isPending}>
              Draft the email
            </Button>
          </Grid>
        </Grid>
      </Section>
      {draft.data && <DraftSection draft={draft.data} onSent={startOver} />}
    </>
  );
}

function DraftSection({ draft, onSent }: { draft: Draft; onSent: () => void }) {
  const send = useStartJob(api.send);
  const disabled = useBusy() || send.isPending;
  const contact_ids = [draft.contact_id];
  return (
    <Section
      title={`To ${draft.recipient} at ${draft.company}`}
      description={`Trying ${draft.address} first. Each try takes a minute or two, so keep this computer on.`}
    >
      <EmailPreview subject={draft.subject} body={draft.body} />
      <Stack direction="row" spacing={1}>
        <Button
          variant="contained"
          disabled={disabled}
          onClick={() => send.mutate({ contact_ids, sample: false }, { onSuccess: onSent })}
        >
          Send
        </Button>
        <Button disabled={disabled} onClick={() => send.mutate({ contact_ids, sample: true })}>
          Send me a sample
        </Button>
      </Stack>
    </Section>
  );
}
