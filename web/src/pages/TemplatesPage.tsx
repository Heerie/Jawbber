import Button from "@mui/material/Button";
import Grid from "@mui/material/Grid";
import Stack from "@mui/material/Stack";
import Tab from "@mui/material/Tab";
import Tabs from "@mui/material/Tabs";
import TextField from "@mui/material/TextField";
import { useState } from "react";

import { api, type ContactKind, type SettingsView, type Template } from "../api";
import { EmailPreview } from "../components/EmailPreview";
import { Section } from "../components/Section";
import { useChangeSettings, useSettings } from "../hooks";

const KINDS: Record<ContactKind, string> = {
  leader: "Leaders",
  hiring: "Hiring teams",
  recruiter: "Recruiters",
};

export function TemplatesPage() {
  const { data } = useSettings();
  return data ? <TemplateEditor view={data} /> : null;
}

function TemplateEditor({ view: { settings, placeholders } }: { view: SettingsView }) {
  const [kind, setKind] = useState<ContactKind>("leader");
  const [templates, setTemplates] = useState(settings.templates);
  const save = useChangeSettings(api.saveSettings);

  const template = templates[kind];
  const change = (changes: Partial<Template>) =>
    setTemplates({ ...templates, [kind]: { ...template, ...changes } });
  const unsaved = JSON.stringify(templates) !== JSON.stringify(settings.templates);

  const example: Record<string, string> = {
    first_name: kind === "hiring" ? "Acme team" : "Asha",
    company: "Acme",
    role: settings.target_role || "Data Scientist",
    sender_name: settings.full_name || "Your Name",
    phone: settings.phone,
    link: settings.link,
  };

  return (
    <Section
      title="Email templates"
      description="Make these sound like you. Your resume is attached to every email."
      action={
        <Button
          variant="contained"
          disabled={!unsaved}
          loading={save.isPending}
          onClick={() => save.mutate({ ...settings, templates })}
        >
          Save
        </Button>
      }
    >
      <Tabs value={kind} onChange={(_, value: ContactKind) => setKind(value)}>
        {Object.entries(KINDS).map(([value, label]) => (
          <Tab key={value} value={value} label={label} />
        ))}
      </Tabs>
      <Grid container spacing={3}>
        <Grid size={{ xs: 12, md: 6 }}>
          <Stack spacing={2}>
            <TextField
              label="Subject"
              value={template.subject}
              onChange={(event) => change({ subject: event.target.value })}
            />
            <TextField
              label="Email"
              helperText={`You can use ${placeholders.map((name) => `{${name}}`).join(", ")}.`}
              value={template.body}
              onChange={(event) => change({ body: event.target.value })}
              multiline
              minRows={14}
            />
          </Stack>
        </Grid>
        <Grid size={{ xs: 12, md: 6 }}>
          <EmailPreview {...fillIn(template, example)} />
        </Grid>
      </Grid>
    </Section>
  );
}

/** Fill in a template for the live preview, the way the server does it. */
function fillIn({ subject, body }: Template, values: Record<string, string>): Template {
  const fill = (text: string) =>
    text.replace(/{(\w+)}/g, (placeholder, name: string) => values[name] ?? placeholder);
  const lines = body.split("\n").filter((line) => !line.trim() || fill(line).trim());
  return { subject: fill(subject), body: lines.map(fill).join("\n") };
}
