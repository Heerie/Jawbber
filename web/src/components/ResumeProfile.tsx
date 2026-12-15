import AutoAwesomeIcon from "@mui/icons-material/AutoAwesome";
import Button from "@mui/material/Button";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { api, type Profile } from "../api";
import { useBusy, useStartJob } from "../hooks";
import { Section } from "./Section";

const TITLE = "How Claude reads your resume";

/** Claude's summary of the resume, which steers every search. The user can correct it. */
export function ResumeProfile({ profile, hasResume }: { profile: Profile | null; hasResume: boolean }) {
  const read = useStartJob<void>(api.readResume);
  const busy = useBusy();

  if (profile) return <ProfileEditor key={profile.summary} profile={profile} />;
  return (
    <Section
      title={TITLE}
      description={
        hasResume
          ? "Claude reads your resume once, and uses what it learns in every search."
          : "Add your resume in Settings, so Claude can find companies that fit you."
      }
    >
      {hasResume && (
        <Button
          variant="contained"
          startIcon={<AutoAwesomeIcon />}
          disabled={busy || read.isPending}
          onClick={() => read.mutate()}
          sx={{ alignSelf: "flex-start" }}
        >
          Read my resume
        </Button>
      )}
    </Section>
  );
}

function ProfileEditor({ profile }: { profile: Profile }) {
  const [summary, setSummary] = useState(profile.summary);
  const client = useQueryClient();
  const save = useMutation({
    mutationFn: api.correctProfile,
    onSuccess: (saved) => client.setQueryData(["profile"], saved),
  });
  const changed = summary.trim() !== profile.summary;

  return (
    <Section
      title={TITLE}
      description="Every search uses this. If Claude got something wrong or missed something, correct it here."
    >
      <TextField
        label="Your background"
        value={summary}
        onChange={(event) => setSummary(event.target.value)}
        multiline
        minRows={3}
        slotProps={{ htmlInput: { maxLength: 3000 } }}
      />
      <Stack direction="row" spacing={2} sx={{ alignItems: "center" }}>
        <Button
          variant="outlined"
          disabled={!changed || !summary.trim()}
          loading={save.isPending}
          onClick={() => save.mutate({ ...profile, summary: summary.trim() })}
        >
          Save
        </Button>
        {profile.roles.length > 0 && (
          <Typography variant="body2" color="textSecondary">
            Roles that fit you: {profile.roles.join(", ")}
          </Typography>
        )}
      </Stack>
    </Section>
  );
}
