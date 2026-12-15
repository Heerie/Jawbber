import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";

import type { SettingsView } from "../api";
import { ActivitySection } from "../components/ActivitySection";
import { CompaniesSection } from "../components/CompaniesSection";
import { ResumeSection } from "../components/ResumeSection";
import { SearchSection } from "../components/SearchSection";
import { useClaude, useDashboard, useProfile, useSettings } from "../hooks";
import { riseIn, tone } from "../theme";

export type View = "home" | "templates" | "settings";

/** Everything in one place, in the order people do it. */
export function HomePage({ onOpen }: { onOpen: (view: View) => void }) {
  const dashboard = useDashboard();
  const profile = useProfile();
  const settings = useSettings().data;
  const problem = dashboard.error ?? profile.error;
  if (problem) return <Alert severity="error">{problem.message}</Alert>;
  const data = dashboard.data;
  if (!data || !settings || profile.isPending) return null;

  const background = profile.data ?? null;
  return (
    <Stack spacing={3}>
      <SetupNotice view={settings} onOpen={onOpen} />
      <ResumeSection uploaded={settings.setup.resume} profile={background} />
      <SearchSection
        // A new reading of the resume brings new roles.
        key={background?.roles.join() ?? "no resume"}
        lastSearch={data.last_search}
        profile={background}
      />
      {data.companies.length > 0 && (
        <CompaniesSection
          companies={data.companies}
          role={data.last_search?.roles[0] ?? background?.roles[0] ?? ""}
        />
      )}
      {data.emails.length + data.replies.length > 0 && (
        <ActivitySection emails={data.emails} replies={data.replies} />
      )}
    </Stack>
  );
}

/** What's left to set up, each a click away. */
function SetupNotice({ view, onOpen }: { view: SettingsView; onOpen: (view: View) => void }) {
  const claude = useClaude().data;
  const written = Object.values(view.settings.templates).some((t) => t.subject && t.body);
  const steps: [boolean, string, View][] = [
    [Boolean(claude?.signed_in), "Connect Claude", "settings"],
    [view.setup.gmail, "Connect Gmail", "settings"],
    [view.setup.name, "Add your name", "settings"],
    [written, "Write your emails", "templates"],
  ];
  const missing = steps.filter(([done]) => !done);
  if (!claude || missing.length === 0) return null;

  return (
    <Box
      sx={{
        p: 2.5,
        borderRadius: "24px",
        bgcolor: tone.primaryContainer,
        color: tone.onPrimaryContainer,
        animation: riseIn(),
      }}
    >
      <Typography variant="subtitle1">Finish setting up</Typography>
      <Typography variant="body2" sx={{ opacity: 0.85, mb: 1.5 }}>
        Jawbber can search once Claude is connected. Sending needs the rest.
      </Typography>
      <Stack direction="row" sx={{ flexWrap: "wrap", gap: 1 }}>
        {missing.map(([, label, target]) => (
          <Button
            key={label}
            onClick={() => onOpen(target)}
            sx={{ bgcolor: tone.onPrimaryContainer, color: tone.primaryContainer, "&:hover": { bgcolor: "#fff" } }}
          >
            {label}
          </Button>
        ))}
      </Stack>
    </Box>
  );
}
