import UploadFileIcon from "@mui/icons-material/UploadFile";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import Grid from "@mui/material/Grid";
import MenuItem from "@mui/material/MenuItem";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useState, type ReactNode } from "react";

import { api, type SettingsView } from "../api";
import { ExternalLink } from "../components/ExternalLink";
import { Section } from "../components/Section";
import { useBusy, useChangeSettings, useClaude, useSettings, useStartJob } from "../hooks";

const MODEL_NAMES: Record<string, string> = {
  default: "Your plan's default",
  opus: "Opus",
  sonnet: "Sonnet",
  haiku: "Haiku",
};

export function SettingsPage() {
  const { data } = useSettings();
  if (!data) return null;
  return (
    <Grid container spacing={3}>
      <Grid size={{ xs: 12, md: 6 }}>
        <Stack spacing={3}>
          <ClaudeSection />
          <GmailSection connected={data.setup.gmail} address={data.settings.gmail_address} />
          <ResumeSection added={data.setup.resume} />
        </Stack>
      </Grid>
      <Grid size={{ xs: 12, md: 6 }}>
        <PreferencesSection view={data} />
      </Grid>
    </Grid>
  );
}

function ClaudeSection() {
  const { data: account, isFetching, refetch } = useClaude();
  if (!account) return null;
  return (
    <Section
      title="Claude"
      description="Jawbber runs Claude Code on this computer, using the plan you're signed in to there. It never sees your login."
      action={account.signed_in && <DoneChip label="Connected" />}
    >
      {account.signed_in ? (
        <Typography>
          {account.email || "Signed in"}
          {account.plan && `, ${account.plan} plan`}
        </Typography>
      ) : (
        <Typography component="ol" variant="body2" sx={{ m: 0, pl: 2.5 }}>
          {!account.installed && (
            <li>
              <ExternalLink href="https://code.claude.com/docs/en/setup">
                Install Claude Code
              </ExternalLink>
              , then restart Jawbber.
            </li>
          )}
          <li>
            Run <code>claude auth login</code> in a terminal, and sign in with your Claude account.
          </li>
          <li>Come back to this page.</li>
        </Typography>
      )}
      <Button
        variant="outlined"
        loading={isFetching}
        onClick={() => refetch()}
        sx={{ alignSelf: "flex-start" }}
      >
        Check again
      </Button>
    </Section>
  );
}

function GmailSection({ connected, address: saved }: { connected: boolean; address: string }) {
  const [address, setAddress] = useState(saved);
  const [password, setPassword] = useState("");
  const connect = useChangeSettings(api.connectGmail);
  return (
    <Section
      title="Gmail"
      description={
        <>
          Turn on 2-Step Verification in your Google account, then create an{" "}
          <ExternalLink href="https://myaccount.google.com/apppasswords">app password</ExternalLink>{" "}
          for Jawbber.
        </>
      }
      action={connected && <DoneChip label="Connected" />}
    >
      <Form
        onSubmit={() =>
          connect.mutate(
            { address: address.trim(), app_password: password },
            { onSuccess: () => setPassword("") },
          )
        }
      >
        <TextField
          type="email"
          label="Gmail address"
          required
          value={address}
          onChange={(event) => setAddress(event.target.value)}
        />
        <PasswordField label="App password" value={password} onChange={setPassword} />
        <SubmitButton loading={connect.isPending}>Connect</SubmitButton>
      </Form>
    </Section>
  );
}

function ResumeSection({ added }: { added: boolean }) {
  const upload = useChangeSettings(api.uploadResume);
  const read = useStartJob<void>(api.readResume);
  const claude = useClaude().data;
  const busy = useBusy();

  const choose = (file: File) =>
    upload.mutate(file, {
      // Claude reads the new resume right away if it can. Otherwise the Companies page offers to.
      onSuccess: () => claude?.signed_in && !busy && read.mutate(),
    });

  return (
    <Section
      title="Resume"
      description="Attached to every email. Claude reads it to work out which companies fit you."
      action={added && <DoneChip label="Added" />}
    >
      <Button
        component="label"
        variant="outlined"
        startIcon={<UploadFileIcon />}
        loading={upload.isPending}
        sx={{ alignSelf: "flex-start" }}
      >
        {added ? "Replace PDF" : "Choose PDF"}
        <input
          hidden
          type="file"
          accept="application/pdf"
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (file) choose(file);
            event.target.value = "";
          }}
        />
      </Button>
    </Section>
  );
}

function PreferencesSection({ view }: { view: SettingsView }) {
  const [settings, setSettings] = useState(view.settings);
  const [blocked, setBlocked] = useState(view.settings.blocked_domains.join("\n"));
  const save = useChangeSettings(api.saveSettings);

  const field = (name: "full_name" | "phone" | "link" | "model") => ({
    value: settings[name],
    onChange: (event: { target: { value: string } }) =>
      setSettings({ ...settings, [name]: event.target.value }),
  });

  return (
    <Section title="You and your emails">
      <Form
        onSubmit={() =>
          save.mutate({ ...settings, blocked_domains: blocked.split(/[\s,]+/).filter(Boolean) })
        }
      >
        <TextField label="Full name" required {...field("full_name")} />
        <TextField label="Phone" type="tel" {...field("phone")} />
        <TextField label="LinkedIn or website" {...field("link")} />
        <TextField
          label="Never contact"
          helperText="One domain per line. Add your current employer's, such as example.com."
          value={blocked}
          onChange={(event) => setBlocked(event.target.value)}
          multiline
          minRows={2}
        />
        <TextField
          label="Most emails in a day"
          type="number"
          helperText="Up to 100. Gmail can lock an account that suddenly sends a lot."
          value={settings.daily_limit}
          onChange={(event) =>
            setSettings({ ...settings, daily_limit: Number(event.target.value) })
          }
          slotProps={{ htmlInput: { min: 1, max: 100 } }}
        />
        <TextField
          select
          label="Claude model"
          helperText="Opus is the most thorough. Sonnet and Haiku use less of your plan."
          {...field("model")}
        >
          {view.models.map((model) => (
            <MenuItem key={model} value={model}>
              {MODEL_NAMES[model] ?? model}
            </MenuItem>
          ))}
        </TextField>
        <SubmitButton loading={save.isPending}>Save</SubmitButton>
      </Form>
    </Section>
  );
}

function Form({ onSubmit, children }: { onSubmit: () => void; children: ReactNode }) {
  return (
    <Stack
      component="form"
      spacing={2}
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit();
      }}
    >
      {children}
    </Stack>
  );
}

function SubmitButton({ loading, children }: { loading: boolean; children: string }) {
  return (
    <Button type="submit" variant="contained" loading={loading} sx={{ alignSelf: "flex-start" }}>
      {children}
    </Button>
  );
}

interface PasswordFieldProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
}

function PasswordField({ label, value, onChange }: PasswordFieldProps) {
  return (
    <TextField
      type="password"
      label={label}
      required
      helperText="Stored in this computer's keychain."
      value={value}
      onChange={(event) => onChange(event.target.value)}
      slotProps={{ htmlInput: { autoComplete: "off" } }}
    />
  );
}

function DoneChip({ label }: { label: string }) {
  return <Chip size="small" color="success" label={label} />;
}
