import SearchIcon from "@mui/icons-material/Search";
import Button from "@mui/material/Button";
import MenuItem from "@mui/material/MenuItem";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import { useState } from "react";

import { api } from "../api";
import { useBusy, useStartJob } from "../hooks";
import { Section } from "./Section";

const LIMITS = [5, 10, 20, 50];
const EXAMPLE =
  "Example: data scientist or computer vision roles at space-tech and deep-tech startups in " +
  "Bangalore, Mumbai and Hyderabad. I have one year of experience.";

export function SearchForm({ lastSearch, cost }: { lastSearch: string; cost: number }) {
  const [prompt, setPrompt] = useState(lastSearch);
  const [limit, setLimit] = useState(20);
  const search = useStartJob(api.findCompanies);
  const busy = useBusy();

  return (
    <Section
      title="What job are you looking for?"
      description={
        "Claude searches the web and lists companies that fit." +
        (cost ? ` You've used about $${cost.toFixed(2)} of Claude so far.` : "")
      }
    >
      <Stack
        component="form"
        spacing={2}
        onSubmit={(event) => {
          event.preventDefault();
          search.mutate({ prompt, limit });
        }}
      >
        <TextField
          label="Role, industry, city, and anything else that matters"
          placeholder={EXAMPLE}
          value={prompt}
          onChange={(event) => setPrompt(event.target.value)}
          multiline
          minRows={2}
          slotProps={{ inputLabel: { shrink: true }, htmlInput: { maxLength: 2000 } }}
        />
        <Stack direction="row" spacing={2}>
          <TextField
            select
            label="Companies"
            value={limit}
            onChange={(event) => setLimit(Number(event.target.value))}
            sx={{ width: 120 }}
          >
            {LIMITS.map((value) => (
              <MenuItem key={value} value={value}>
                {value}
              </MenuItem>
            ))}
          </TextField>
          <Button
            type="submit"
            variant="contained"
            startIcon={<SearchIcon />}
            disabled={prompt.trim().length < 10 || busy || search.isPending}
          >
            Find companies
          </Button>
        </Stack>
      </Stack>
    </Section>
  );
}
