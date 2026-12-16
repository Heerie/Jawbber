import DescriptionOutlinedIcon from "@mui/icons-material/DescriptionOutlined";
import UploadFileIcon from "@mui/icons-material/UploadFile";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import CircularProgress from "@mui/material/CircularProgress";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRef, useState } from "react";

import { api, type Profile } from "../api";
import { useBusy, useChangeSettings, useClaude, useJob, useStartJob } from "../hooks";
import { tone } from "../theme";
import { Section } from "./Section";

/** Step one: the resume, and what Claude understood from it. */
export function ResumeSection({ uploaded, profile }: { uploaded: boolean; profile: Profile | null }) {
  const upload = useChangeSettings(api.uploadResume);
  const read = useStartJob<void>(api.readResume);
  const claude = useClaude().data;
  const busy = useBusy("research");
  const reading = useJob("research")?.label === "Reading your resume" && busy;

  const choose = (file: File) =>
    upload.mutate(file, {
      // Claude reads it straight away. Without Claude, the button below does it later.
      onSuccess: () => claude?.signed_in && !busy && read.mutate(),
    });

  return (
    <Section
      title="Your resume"
      description="Claude reads it once to understand your background, then fills in the roles that fit you."
      action={uploaded && <PickFile label="Replace" onPick={choose} busy={upload.isPending} />}
    >
      {!uploaded ? (
        <DropZone onPick={choose} busy={upload.isPending} />
      ) : reading ? (
        <Stack direction="row" spacing={1.5} sx={{ alignItems: "center", color: "text.secondary" }}>
          <CircularProgress size={18} />
          <Typography variant="body2">Claude is reading your resume</Typography>
        </Stack>
      ) : profile ? (
        <Background key={profile.summary} profile={profile} />
      ) : (
        <Button
          variant="contained"
          onClick={() => read.mutate()}
          disabled={busy || !claude?.signed_in}
          sx={{ alignSelf: "flex-start" }}
        >
          {claude?.signed_in ? "Read my resume" : "Connect Claude in Settings to read it"}
        </Button>
      )}
    </Section>
  );
}

function DropZone({ onPick, busy }: { onPick: (file: File) => void; busy: boolean }) {
  const [over, setOver] = useState(false);
  return (
    <Box
      onDragOver={(event) => {
        event.preventDefault();
        setOver(true);
      }}
      onDragLeave={() => setOver(false)}
      onDrop={(event) => {
        event.preventDefault();
        setOver(false);
        const file = event.dataTransfer.files[0];
        if (file) onPick(file);
      }}
      sx={{
        display: "grid",
        justifyItems: "center",
        gap: 1.5,
        py: 5,
        borderRadius: "16px",
        border: `1px dashed ${over ? tone.primary : tone.outline}`,
        bgcolor: over ? `color-mix(in srgb, ${tone.primary} 8%, transparent)` : "transparent",
        transition: "background-color 200ms, border-color 200ms",
      }}
    >
      <DescriptionOutlinedIcon sx={{ fontSize: 40, color: tone.primary }} />
      <Typography color="textSecondary">Drop your resume here, as a PDF</Typography>
      <PickFile label="Choose file" onPick={onPick} busy={busy} filled />
    </Box>
  );
}

interface PickFileProps {
  label: string;
  onPick: (file: File) => void;
  busy: boolean;
  filled?: boolean;
}

function PickFile({ label, onPick, busy, filled }: PickFileProps) {
  const input = useRef<HTMLInputElement>(null);
  return (
    <Button
      variant={filled ? "contained" : "outlined"}
      startIcon={<UploadFileIcon />}
      loading={busy}
      onClick={() => input.current?.click()}
    >
      {label}
      <input
        ref={input}
        hidden
        type="file"
        accept="application/pdf"
        onChange={(event) => {
          const file = event.target.files?.[0];
          if (file) onPick(file);
          event.target.value = "";
        }}
      />
    </Button>
  );
}

/** What Claude understood. People correct it here, since every search relies on it. */
function Background({ profile }: { profile: Profile }) {
  const [editing, setEditing] = useState(false);
  const [summary, setSummary] = useState(profile.summary);
  const client = useQueryClient();
  const save = useMutation({
    mutationFn: api.correctProfile,
    onSuccess: (saved) => {
      client.setQueryData(["profile"], saved);
      setEditing(false);
    },
  });

  if (!editing) {
    return (
      <Stack spacing={1.5} sx={{ alignItems: "flex-start" }}>
        <Typography variant="body2" color="textSecondary" sx={{ lineHeight: 1.7 }}>
          {profile.summary}
        </Typography>
        <Button size="small" onClick={() => setEditing(true)} sx={{ ml: -1.5 }}>
          Correct this
        </Button>
      </Stack>
    );
  }
  return (
    <Stack spacing={1.5}>
      <TextField
        label="Your background, as Claude understands it"
        value={summary}
        onChange={(event) => setSummary(event.target.value)}
        multiline
        minRows={3}
        autoFocus
        slotProps={{ htmlInput: { maxLength: 3000 } }}
      />
      <Stack direction="row" spacing={1}>
        <Button
          variant="contained"
          loading={save.isPending}
          disabled={!summary.trim()}
          onClick={() => save.mutate({ ...profile, summary: summary.trim() })}
        >
          Save
        </Button>
        <Button
          onClick={() => {
            setSummary(profile.summary);
            setEditing(false);
          }}
        >
          Cancel
        </Button>
      </Stack>
    </Stack>
  );
}
