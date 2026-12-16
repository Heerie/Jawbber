import CheckIcon from "@mui/icons-material/Check";
import SearchIcon from "@mui/icons-material/Search";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import MenuItem from "@mui/material/MenuItem";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useState } from "react";

import { api, type Profile, type Search } from "../api";
import { useBusy, useSettings, useStartJob } from "../hooks";
import { tone } from "../theme";
import { Section } from "./Section";
import { TagInput } from "./TagInput";

const LIMITS = [25, 50, 100];

interface SearchSectionProps {
  lastSearch: Search | null;
  /** Without it, nothing can be searched: the roles come from the resume. */
  profile: Profile | null;
}

/** Step two: roles and cities. Claude then finds the companies and the people there. */
export function SearchSection({ lastSearch, profile }: SearchSectionProps) {
  const [search, setSearch] = useState<Search>(
    lastSearch ?? { roles: profile?.roles ?? [], cities: [], details: "", limit: 25 },
  );
  const cities = useSettings().data?.cities ?? [];
  const start = useStartJob(api.findOpenings);
  const busy = useBusy("research");
  const change = (changes: Partial<Search>) => setSearch({ ...search, ...changes });
  const toggle = (city: string) =>
    change({
      cities: search.cities.includes(city)
        ? search.cities.filter((c) => c !== city)
        : [...search.cities, city],
    });

  return (
    <Section
      title="Roles and cities"
      description="Claude finds every company that fits, starting with open roles, then the people to write to there."
    >
      <TagInput
        label="Roles"
        values={search.roles}
        onChange={(roles) => change({ roles })}
        placeholder={profile ? "Type a role and press Enter" : "Upload your resume first"}
        suggestions={profile?.roles}
        disabled={!profile}
      />
      <Stack spacing={1}>
        <Typography variant="body2" color="textSecondary">
          Cities {search.cities.length === 0 && "· all, unless you choose some"}
        </Typography>
        <Stack direction="row" sx={{ flexWrap: "wrap", gap: 1 }}>
          {cities.map((city) => {
            const chosen = search.cities.includes(city);
            return (
              <Chip
                key={city}
                label={city}
                icon={chosen ? <CheckIcon /> : undefined}
                variant={chosen ? "filled" : "outlined"}
                onClick={() => toggle(city)}
                disabled={!profile}
                sx={{
                  transition: "background-color 150ms",
                  ...(chosen && { bgcolor: tone.primaryContainer, color: tone.onPrimaryContainer }),
                  "& .MuiChip-icon": { color: "inherit" },
                }}
              />
            );
          })}
        </Stack>
      </Stack>
      <TextField
        label="Anything else (optional)"
        placeholder="Startups only, deep tech, no consulting firms"
        value={search.details}
        onChange={(event) => change({ details: event.target.value })}
        disabled={!profile}
        slotProps={{ inputLabel: { shrink: true }, htmlInput: { maxLength: 1000 } }}
      />
      <Stack direction="row" sx={{ alignItems: "center", flexWrap: "wrap", gap: 1.5 }}>
        <Button
          variant="contained"
          startIcon={<SearchIcon />}
          disabled={!profile || search.roles.length === 0 || busy || start.isPending}
          onClick={() => start.mutate(search)}
        >
          Find openings
        </Button>
        <TextField
          select
          size="small"
          label="Up to"
          value={search.limit}
          onChange={(event) => change({ limit: Number(event.target.value) })}
          disabled={!profile}
          sx={{ width: 150 }}
        >
          {LIMITS.map((value) => (
            <MenuItem key={value} value={value}>
              {value} companies
            </MenuItem>
          ))}
        </TextField>
        <Typography variant="caption" color="textSecondary">
          Bigger searches use more of your Claude plan.
        </Typography>
      </Stack>
    </Section>
  );
}
