import SearchIcon from "@mui/icons-material/Search";
import Autocomplete from "@mui/material/Autocomplete";
import Button from "@mui/material/Button";
import MenuItem from "@mui/material/MenuItem";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import { useState } from "react";

import { api, type Search } from "../api";
import { useBusy, useSettings, useStartJob } from "../hooks";
import { Section } from "./Section";

const LIMITS = [5, 10, 20, 50];
const NEW_SEARCH: Search = { prompt: "", cities: [], limit: 20 };
const EXAMPLE =
  "Example: data scientist or computer vision roles at space-tech and deep-tech startups. " +
  "I have one year of experience.";

export function SearchForm({ lastSearch, cost }: { lastSearch: Search | null; cost: number }) {
  const [search, setSearch] = useState(lastSearch ?? NEW_SEARCH);
  const cities = useSettings().data?.cities ?? [];
  const start = useStartJob(api.findCompanies);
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
          start.mutate(search);
        }}
      >
        <TextField
          label="Role, industry, and anything else that matters"
          placeholder={EXAMPLE}
          value={search.prompt}
          onChange={(event) => setSearch({ ...search, prompt: event.target.value })}
          multiline
          minRows={2}
          slotProps={{ inputLabel: { shrink: true }, htmlInput: { maxLength: 2000 } }}
        />
        <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
          <Autocomplete
            multiple
            disableCloseOnSelect
            size="small"
            options={cities}
            value={search.cities}
            onChange={(_, chosen) => setSearch({ ...search, cities: chosen })}
            renderInput={(params) => (
              <TextField
                {...params}
                label="Cities"
                placeholder={search.cities.length ? "" : "All metro cities in India"}
                slotProps={{
                  ...params.slotProps,
                  inputLabel: { ...params.slotProps.inputLabel, shrink: true },
                }}
              />
            )}
            sx={{ flexGrow: 1 }}
          />
          <TextField
            select
            label="Companies"
            value={search.limit}
            onChange={(event) => setSearch({ ...search, limit: Number(event.target.value) })}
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
            disabled={search.prompt.trim().length < 10 || busy || start.isPending}
            sx={{ alignSelf: "flex-start", height: 40, flexShrink: 0 }}
          >
            Find companies
          </Button>
        </Stack>
      </Stack>
    </Section>
  );
}
