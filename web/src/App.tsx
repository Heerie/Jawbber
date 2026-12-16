import SendIcon from "@mui/icons-material/Send";
import SettingsOutlinedIcon from "@mui/icons-material/SettingsOutlined";
import Alert from "@mui/material/Alert";
import AppBar from "@mui/material/AppBar";
import Box from "@mui/material/Box";
import Container from "@mui/material/Container";
import IconButton from "@mui/material/IconButton";
import Snackbar from "@mui/material/Snackbar";
import Stack from "@mui/material/Stack";
import Tab from "@mui/material/Tab";
import Tabs from "@mui/material/Tabs";
import Toolbar from "@mui/material/Toolbar";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { MutationCache, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";

import { JobPanels } from "./components/JobPanel";
import { HomePage, type View } from "./pages/HomePage";
import { SettingsPage } from "./pages/SettingsPage";
import { TemplatesPage } from "./pages/TemplatesPage";
import { tone } from "./theme";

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
      <JobPanels />
      <Snackbar
        open={error !== ""}
        autoHideDuration={8000}
        onClose={(_, reason) => reason !== "clickaway" && setError("")}
        anchorOrigin={{ vertical: "bottom", horizontal: "left" }}
      >
        <Alert
          severity="error"
          variant="filled"
          onClose={() => setError("")}
          sx={{
            bgcolor: tone.surfaceHighest,
            color: tone.text,
            "& .MuiAlert-icon": { color: tone.red },
          }}
        >
          {error}
        </Alert>
      </Snackbar>
    </QueryClientProvider>
  );
}

function Shell() {
  const [view, setView] = useState<View>("home");
  const open = (next: View) => {
    setView(next);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <>
      <AppBar position="sticky" elevation={0} sx={{ bgcolor: tone.background, color: tone.text }}>
        <Toolbar sx={{ gap: { xs: 1, sm: 3 } }}>
          <Stack direction="row" spacing={1.25} sx={{ alignItems: "center" }}>
            <Box
              sx={{
                display: "grid",
                placeItems: "center",
                width: 32,
                height: 32,
                borderRadius: "50%",
                bgcolor: tone.primary,
                color: tone.onPrimary,
              }}
            >
              <SendIcon sx={{ fontSize: 16, ml: 0.25 }} />
            </Box>
            <Typography
              variant="h6"
              component="h1"
              sx={{ fontWeight: 400, display: { xs: "none", sm: "block" } }}
            >
              Jawbber
            </Typography>
          </Stack>
          <Tabs
            value={view === "settings" ? false : view}
            onChange={(_, next: View) => open(next)}
            sx={{ flex: 1, alignSelf: "flex-end" }}
          >
            <Tab label="Home" value="home" />
            <Tab label="Templates" value="templates" />
          </Tabs>
          <Tooltip title="Settings">
            <IconButton aria-label="Settings" onClick={() => open("settings")}>
              <SettingsOutlinedIcon />
            </IconButton>
          </Tooltip>
        </Toolbar>
      </AppBar>
      <Container component="main" maxWidth="md" sx={{ py: 3, pb: 16 }}>
        {view === "home" && <HomePage onOpen={open} />}
        {view === "templates" && <TemplatesPage />}
        {view === "settings" && <SettingsPage onBack={() => open("home")} />}
      </Container>
    </>
  );
}
