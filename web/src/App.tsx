import SendIcon from "@mui/icons-material/Send";
import Alert from "@mui/material/Alert";
import AppBar from "@mui/material/AppBar";
import Button from "@mui/material/Button";
import Container from "@mui/material/Container";
import Snackbar from "@mui/material/Snackbar";
import Stack from "@mui/material/Stack";
import Tab from "@mui/material/Tab";
import Tabs from "@mui/material/Tabs";
import Toolbar from "@mui/material/Toolbar";
import Typography from "@mui/material/Typography";
import { MutationCache, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";

import type { Setup } from "./api";
import { JobCard } from "./components/JobCard";
import { useSettings } from "./hooks";
import { ActivityPage } from "./pages/ActivityPage";
import { CompaniesPage } from "./pages/CompaniesPage";
import { RecruiterPage } from "./pages/RecruiterPage";
import { SettingsPage } from "./pages/SettingsPage";
import { TemplatesPage } from "./pages/TemplatesPage";

const PAGES = {
  Companies: CompaniesPage,
  Recruiters: RecruiterPage,
  Activity: ActivityPage,
  Templates: TemplatesPage,
  Settings: SettingsPage,
};
type PageName = keyof typeof PAGES;

const SETUP_STEPS: [keyof Setup, string][] = [
  ["claude", "connect Claude"],
  ["gmail", "connect Gmail"],
  ["profile", "add your name and role"],
  ["resume", "add your resume"],
];

export function App() {
  const [error, setError] = useState("");
  const [client] = useState(
    () =>
      new QueryClient({
        mutationCache: new MutationCache({ onError: (problem) => setError(problem.message) }),
      }),
  );
  return (
    <QueryClientProvider client={client}>
      <Shell />
      <Snackbar
        open={error !== ""}
        autoHideDuration={8000}
        onClose={(_, reason) => reason !== "clickaway" && setError("")}
      >
        <Alert severity="error" variant="filled" onClose={() => setError("")}>
          {error}
        </Alert>
      </Snackbar>
    </QueryClientProvider>
  );
}

function Shell() {
  const [page, setPage] = useState<PageName>("Companies");
  const Page = PAGES[page];
  return (
    <>
      <AppBar position="sticky">
        <Toolbar sx={{ flexWrap: "wrap", columnGap: 4 }}>
          <Stack direction="row" spacing={1} sx={{ alignItems: "center", py: 1 }}>
            <SendIcon fontSize="small" />
            <Typography variant="h6" component="h1">
              Jawbber
            </Typography>
          </Stack>
          <Tabs
            value={page}
            onChange={(_, name: PageName) => setPage(name)}
            textColor="inherit"
            variant="scrollable"
            slotProps={{ indicator: { sx: { bgcolor: "currentColor" } } }}
          >
            {Object.keys(PAGES).map((name) => (
              <Tab key={name} label={name} value={name} />
            ))}
          </Tabs>
        </Toolbar>
      </AppBar>
      <Container component="main" sx={{ py: 3 }}>
        <Stack spacing={3}>
          {page !== "Settings" && <SetupAlert onOpenSettings={() => setPage("Settings")} />}
          <JobCard />
          <Page />
        </Stack>
      </Container>
    </>
  );
}

function SetupAlert({ onOpenSettings }: { onOpenSettings: () => void }) {
  const { data, error } = useSettings();
  if (error) return <Alert severity="error">{error.message}</Alert>;
  if (!data) return null;

  const missing = SETUP_STEPS.filter(([step]) => !data.setup[step]).map(([, text]) => text);
  if (missing.length === 0) return null;
  return (
    <Alert
      severity="info"
      action={
        <Button color="inherit" onClick={onOpenSettings}>
          Open settings
        </Button>
      }
    >
      Before you start: {new Intl.ListFormat("en").format(missing)}.
    </Alert>
  );
}
