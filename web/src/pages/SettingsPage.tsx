import ArrowBackIcon from "@mui/icons-material/ArrowBack";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import Grid from "@mui/material/Grid";
import IconButton from "@mui/material/IconButton";
import MenuItem from "@mui/material/MenuItem";
import Paper from "@mui/material/Paper";
import Slide from "@mui/material/Slide";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useState, type ReactNode } from "react";

import { api, type Settings, type SettingsView } from "../api";
import { ExternalLink } from "../components/ExternalLink";
import { Section } from "../components/Section";
import { TagInput } from "../components/TagInput";
import { useChangeSettings, useClaude, useSettings } from "../hooks";
import { tone } from "../theme";

const MODEL_NAMES: Record<string, string> = {
  default: "Your plan's default",
  opus: "Opus",
  sonnet: "Sonnet",
  haiku: "Haiku",
};

export function SettingsPage({ onBack }: { onBack: () => void }) {
  const { data } = useSettings();
  return (
    <Stack spacing={3}>
      <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
        <IconButton aria-label="Back" onClick={onBack}>
          <ArrowBackIcon />
        </IconButton>
        <Typography variant="h1">Settings</Typography>
      </Stack>
      {data && <Preferences key={JSON.stringify(data.settings)} view={data} />}
    </Stack>
  );
}

/** Accounts connect on their own. Everything else is saved together, from the bar at the bottom. */
function Preferences({ view }: { view: SettingsView }) {
  const [settings, setSettings] = useState<Settings>(view.settings);
  const save = useChangeSettings(api.saveSettings);
  const change = (changes: Partial<Settings>) => setSettings({ ...settings, ...changes });
  const text = (name: "full_name" | "phone" | "link") => ({
    value: settings[name],
    onChange: (event: { target: { value: string } }) => change({ [name]: event.target.value }),
  });
  const unsaved = JSON.stringify(settings) !== JSON.stringify(view.settings);

  return (
    <Grid container spacing={3} sx={{ pb: 10 }}>
      <Grid size={{ xs: 12, md: 6 }}>
        <Stack spacing={3}>
          <ClaudeSection>
            <TextField
              select
              label="Model"
              value={settings.model}
              onChange={(event) => change({ model: event.target.value })}
              helperText="Opus is the most thorough. Sonnet and Haiku use less of your plan."
            >
              {view.models.map((model) => (
                <MenuItem key={model} value={model}>
                  {MODEL_NAMES[model] ?? model}
                </MenuItem>
              ))}
            </TextField>
          </ClaudeSection>
          <GmailSection connected={view.setup.gmail} address={view.settings.gmail_address} />
        </Stack>
      </Grid>
      <Grid size={{ xs: 12, md: 6 }}>
        <Stack spacing={3}>
          <Section title="Sending">
            <TextField
              label="Emails per day"
              type="number"
              value={settings.daily_limit}
              onChange={(event) => change({ daily_limit: Number(event.target.value) })}
              helperText="Up to 100. Gmail can lock an account that suddenly sends a lot, so start low."
              slotProps={{ htmlInput: { min: 1, max: 100 } }}
            />
            <TagInput
              label="Never contact"
              values={settings.blocked_domains}
              onChange={(blocked_domains) => change({ blocked_domains })}
              placeholder="example.com, then Enter"
              helperText="Domains Jawbber never emails, such as your current employer's."
            />
          </Section>
          <Section title="You" description="For your emails' signature.">
            <TextField label="Full name" required {...text("full_name")} />
            <TextField label="Phone" type="tel" {...text("phone")} />
            <TextField label="LinkedIn or website" {...text("link")} />
          </Section>
        </Stack>
      </Grid>
      <Slide direction="up" in={unsaved}>
        <Paper
          sx={{
            position: "fixed",
            left: "50%",
            bottom: 24,
            translate: "-50% 0",
            display: "flex",
            alignItems: "center",
            gap: 2,
            pl: 3,
            pr: 1,
            py: 1,
            borderRadius: "999px",
            bgcolor: tone.surfaceHighest,
            boxShadow: "0 4px 16px rgba(0, 0, 0, 0.4)",
          }}
        >
          <Typography variant="body2">Unsaved changes</Typography>
          <Button onClick={() => setSettings(view.settings)}>Discard</Button>
          <Button variant="contained" loading={save.isPending} onClick={() => save.mutate(settings)}>
            Save
          </Button>
        </Paper>
      </Slide>
    </Grid>
  );
}

function ClaudeSection({ children }: { children: ReactNode }) {
  const { data: account, isFetching, refetch } = useClaude();
  return (
    <Section
      title="Claude"
      description="Jawbber uses Claude Code on this computer, with the plan you're signed in to there. It never sees your login."
      action={
        account?.signed_in && (
          <Chip size="small" color="success" variant="outlined" label="Connected" />
        )
      }
    >
      {account?.signed_in ? (
        <Typography>
          {account.email || "Signed in"}
          {account.plan && ` · ${account.plan[0].toUpperCase()}${account.plan.slice(1)} plan`}
        </Typography>
      ) : (
        <>
          <Typography
            component="ol"
            variant="body2"
            color="textSecondary"
            sx={{ m: 0, pl: 2.5, lineHeight: 2 }}
          >
            {account && !account.installed && (
              <li>
                <ExternalLink href="https://code.claude.com/docs/en/setup">
                  Install Claude Code
                </ExternalLink>
                , then restart Jawbber.
              </li>
            )}
            <li>
              Run <code>claude auth login</code> in a terminal and sign in.
            </li>
            <li>Come back here.</li>
          </Typography>
          <Button
            variant="outlined"
            loading={isFetching}
            onClick={() => refetch()}
            sx={{ alignSelf: "flex-start" }}
          >
            Check again
          </Button>
        </>
      )}
      {children}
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
          for Jawbber. It's kept in this computer's keychain.
        </>
      }
      action={
        connected && <Chip size="small" color="success" variant="outlined" label="Connected" />
      }
    >
      <Stack
        component="form"
        spacing={2}
        onSubmit={(event) => {
          event.preventDefault();
          connect.mutate(
            { address: address.trim(), app_password: password },
            { onSuccess: () => setPassword("") },
          );
        }}
      >
        <TextField
          type="email"
          label="Gmail address"
          required
          value={address}
          onChange={(event) => setAddress(event.target.value)}
        />
        <TextField
          type="password"
          label={connected ? "New app password" : "App password"}
          required
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          slotProps={{ htmlInput: { autoComplete: "off" } }}
        />
        <Button
          type="submit"
          variant="contained"
          loading={connect.isPending}
          sx={{ alignSelf: "flex-start" }}
        >
          {connected ? "Update" : "Connect"}
        </Button>
      </Stack>
    </Section>
  );
}
