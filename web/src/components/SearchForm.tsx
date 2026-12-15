import SearchIcon from "@mui/icons-material/Search";
import Autocomplete from "@mui/material/Autocomplete";
import Button from "@mui/material/Button";
import Grid from "@mui/material/Grid";
import MenuItem from "@mui/material/MenuItem";
import TextField from "@mui/material/TextField";
import { useState } from "react";

import { api, type Search } from "../api";
import { useBusy, useSettings, useStartJob } from "../hooks";
import { Section } from "./Section";

const LIMITS = [25, 50, 100];

interface SearchFormProps {
  lastSearch: Search | null;
  /** Roles Claude suggests from the resume. */
  suggestions: string[];
}

export function SearchForm({ lastSearch, suggestions }: SearchFormProps) {
  const [search, setSearch] = useState<Search>(
    lastSearch ?? { roles: suggestions.slice(0, 3), cities: [], details: "", limit: 25 },
  );
  const cities = useSettings().data?.cities ?? [];
  const start = useStartJob(api.findCompanies);
  const busy = useBusy();
  const change = (changes: Partial<Search>) => setSearch({ ...search, ...changes });

  return (
    <Section
      title="What are you looking for?"
      description="Claude finds every company that fits your roles and your resume, starting with those that have openings. Bigger searches use more of your Claude plan."
    >
      <Grid
        container
        spacing={2}
        component="form"
        onSubmit={(event) => {
          event.preventDefault();
          start.mutate(search);
        }}
      >
        <Grid size={{ xs: 12, md: 6 }}>
          <Autocomplete
            multiple
            freeSolo
            autoSelect
            options={suggestions.filter((role) => !search.roles.includes(role))}
            value={search.roles}
            onChange={(_, roles) => change({ roles: roles.map((role) => role.trim()).filter(Boolean) })}
            renderInput={(params) => (
              <TextField
                {...params}
                label="Roles"
                placeholder={search.roles.length ? "" : "Such as Data Scientist. Press Enter after each."}
                slotProps={{
                  ...params.slotProps,
                  inputLabel: { ...params.slotProps.inputLabel, shrink: true },
                }}
              />
            )}
          />
        </Grid>
        <Grid size={{ xs: 12, md: 6 }}>
          <Autocomplete
            multiple
            disableCloseOnSelect
            options={cities}
            value={search.cities}
            onChange={(_, chosen) => change({ cities: chosen })}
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
          />
        </Grid>
        <Grid size={12}>
          <TextField
            label="Anything else (optional)"
            placeholder="Such as: startups only, space or deep tech, no consulting firms."
            value={search.details}
            onChange={(event) => change({ details: event.target.value })}
            slotProps={{ inputLabel: { shrink: true }, htmlInput: { maxLength: 1000 } }}
          />
        </Grid>
        <Grid size="auto">
          <TextField
            select
            label="Up to"
            value={search.limit}
            onChange={(event) => change({ limit: Number(event.target.value) })}
            sx={{ width: 170 }}
          >
            {LIMITS.map((value) => (
              <MenuItem key={value} value={value}>
                {value} companies
              </MenuItem>
            ))}
          </TextField>
        </Grid>
        <Grid size="auto">
          <Button
            type="submit"
            variant="contained"
            startIcon={<SearchIcon />}
            disabled={search.roles.length === 0 || busy || start.isPending}
            sx={{ height: 40 }}
          >
            Find companies
          </Button>
        </Grid>
      </Grid>
    </Section>
  );
}
