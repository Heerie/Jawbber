import CheckIcon from "@mui/icons-material/Check";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import Grid from "@mui/material/Grid";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import ToggleButton from "@mui/material/ToggleButton";
import ToggleButtonGroup from "@mui/material/ToggleButtonGroup";
import Typography from "@mui/material/Typography";
import { useRef, useState } from "react";

import { api, type ContactKind, type SettingsView, type Template } from "../api";
import { EmailPreview } from "../components/EmailPreview";
import { Section } from "../components/Section";
import { useChangeSettings, useSettings } from "../hooks";
import { tone } from "../theme";

const KINDS: Record<ContactKind, string> = {
  leader: "Founders and leaders",
  hiring: "Hiring teams",
  recruiter: "Recruiters",
};

const EXAMPLE: Record<string, string> = {
  first_name: "Asha",
  company: "Acme",
  role: "Data Scientist",
  phone: "+91 98765 43210",
  link: "linkedin.com/in/you",
};

export function TemplatesPage() {
  const { data } = useSettings();
  return data ? <Editor view={data} /> : null;
}

function Editor({ view: { settings, placeholders } }: { view: SettingsView }) {
  const [kind, setKind] = useState<ContactKind>("leader");
  const [templates, setTemplates] = useState(settings.templates);
  const save = useChangeSettings(api.saveSettings);
  const fields = { subject: useRef<HTMLInputElement>(null), body: useRef<HTMLTextAreaElement>(null) };
  const focused = useRef<keyof Template>("body");

  const template = templates[kind];
  const change = (changes: Partial<Template>) =>
    setTemplates({ ...templates, [kind]: { ...template, ...changes } });
  const unsaved = JSON.stringify(templates) !== JSON.stringify(settings.templates);
  const written = (t: Template) => Boolean(t.subject.trim() && t.body.trim());

  /** Put a placeholder where the cursor is, in the field used last. */
  const insert = (placeholder: string) => {
    const name = focused.current;
    const element = fields[name].current;
    const text = template[name];
    const at = element?.selectionStart ?? text.length;
    const end = element?.selectionEnd ?? at;
    change({ [name]: text.slice(0, at) + placeholder + text.slice(end) });
    requestAnimationFrame(() => {
      element?.focus();
      element?.setSelectionRange(at + placeholder.length, at + placeholder.length);
    });
  };

  const values = { ...EXAMPLE, sender_name: settings.full_name || "Your name" };
  return (
    <Section
      title="Your emails"
      description="Write them the way you'd write to a person: they're sent as you wrote them, with your resume attached. Parts in braces are filled in for each email."
      action={
        <Button
          variant="contained"
          disabled={!unsaved}
          loading={save.isPending}
          onClick={() => save.mutate({ ...settings, templates })}
        >
          {unsaved ? "Save" : "Saved"}
        </Button>
      }
    >
      <ToggleButtonGroup
        exclusive
        value={kind}
        onChange={(_, value: ContactKind | null) => value && setKind(value)}
        sx={{
          flexWrap: "wrap",
          "& .MuiToggleButton-root": {
            px: 2,
            gap: 1,
            textTransform: "none",
            borderColor: tone.outline,
            "&.Mui-selected": { bgcolor: tone.primaryContainer, color: tone.onPrimaryContainer },
          },
          "& .MuiToggleButton-root:first-of-type": { borderRadius: "999px 0 0 999px" },
          "& .MuiToggleButton-root:last-of-type": { borderRadius: "0 999px 999px 0" },
        }}
      >
        {Object.entries(KINDS).map(([value, label]) => (
          <ToggleButton key={value} value={value}>
            {written(templates[value as ContactKind]) && <CheckIcon fontSize="small" />}
            {label}
          </ToggleButton>
        ))}
      </ToggleButtonGroup>
      <Grid container spacing={3}>
        <Grid size={{ xs: 12, md: 7 }}>
          <Stack spacing={2}>
            <TextField
              label="Subject"
              value={template.subject}
              inputRef={fields.subject}
              onFocus={() => (focused.current = "subject")}
              onChange={(event) => change({ subject: event.target.value })}
            />
            <TextField
              label="Email"
              placeholder={`Hi {first_name},\n\n…`}
              value={template.body}
              inputRef={fields.body}
              onFocus={() => (focused.current = "body")}
              onChange={(event) => change({ body: event.target.value })}
              multiline
              minRows={12}
              slotProps={{ inputLabel: { shrink: true } }}
            />
            <Stack direction="row" sx={{ flexWrap: "wrap", gap: 1, alignItems: "center" }}>
              <Typography variant="caption" color="textSecondary">
                Insert
              </Typography>
              {placeholders.map((name) => (
                <Chip
                  key={name}
                  size="small"
                  variant="outlined"
                  label={`{${name}}`}
                  onClick={() => insert(`{${name}}`)}
                />
              ))}
            </Stack>
          </Stack>
        </Grid>
        <Grid size={{ xs: 12, md: 5 }}>
          <Typography variant="body2" color="textSecondary" sx={{ mb: 1 }}>
            Preview
          </Typography>
          {written(template) ? (
            <EmailPreview {...fillIn(template, values)} />
          ) : (
            <Typography variant="body2" color="textSecondary">
              Nothing goes to {KINDS[kind].toLowerCase()} until you write this email.
            </Typography>
          )}
        </Grid>
      </Grid>
    </Section>
  );
}

/** Fill in a template for the preview, the way the server does it. */
function fillIn({ subject, body }: Template, values: Record<string, string>): Template {
  const fill = (text: string) =>
    text.replace(/{(\w+)}/g, (placeholder, name: string) => values[name] ?? placeholder);
  const lines = body.split("\n").filter((line) => !line.trim() || fill(line).trim());
  return { subject: fill(subject), body: lines.map(fill).join("\n") };
}
