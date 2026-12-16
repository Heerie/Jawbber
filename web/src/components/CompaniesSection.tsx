import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import PersonAddAlt1Icon from "@mui/icons-material/PersonAddAlt1";
import SearchIcon from "@mui/icons-material/Search";
import SendIcon from "@mui/icons-material/Send";
import Avatar from "@mui/material/Avatar";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Checkbox from "@mui/material/Checkbox";
import Collapse from "@mui/material/Collapse";
import IconButton from "@mui/material/IconButton";
import InputAdornment from "@mui/material/InputAdornment";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { api, type Company, type Contact } from "../api";
import { useBusy, useStartJob } from "../hooks";
import { riseIn, tone } from "../theme";
import { ExternalLink } from "./ExternalLink";
import { RecruiterDialog } from "./RecruiterDialog";
import { Section } from "./Section";
import { SendDialog } from "./SendDialog";
import { StatusChip } from "./StatusChip";

/** Step three: the companies Claude found, and the button that emails them. */
export function CompaniesSection({ companies, role }: { companies: Company[]; role: string }) {
  const [filter, setFilter] = useState("");
  const [dialog, setDialog] = useState<"send" | "recruiter">();
  const findPeople = useStartJob<void>(api.findPeople);
  const researching = useBusy("research");
  const sending = useBusy("mail");

  const count = (...statuses: Company["status"][]) =>
    companies.filter((company) => statuses.includes(company.status)).length;
  const summary = [
    `${companies.length} found`,
    `${companies.length - count("new")} emailed`,
    `${count("delivered", "replied")} delivered`,
    `${count("replied")} replied`,
  ].join(" · ");
  // A search that was stopped can leave companies without people.
  const waiting = companies.filter((company) => company.included && !company.researched).length;
  const wanted = filter.trim().toLowerCase();
  const visible = companies.filter(({ name, city, sector, opening, fit_role }) =>
    `${name} ${city} ${sector} ${opening} ${fit_role}`.toLowerCase().includes(wanted),
  );

  return (
    <Section
      title="Companies"
      description={summary}
      action={
        <Stack direction="row" sx={{ flexWrap: "wrap", gap: 1 }}>
          <Button
            variant="outlined"
            startIcon={<PersonAddAlt1Icon />}
            onClick={() => setDialog("recruiter")}
          >
            Email a recruiter
          </Button>
          <Button
            variant="contained"
            startIcon={<SendIcon />}
            disabled={sending}
            onClick={() => setDialog("send")}
          >
            Review and send
          </Button>
        </Stack>
      }
    >
      <Stack direction="row" spacing={1.5} sx={{ alignItems: "center" }}>
        <TextField
          size="small"
          placeholder="Filter by name, role or city"
          value={filter}
          onChange={(event) => setFilter(event.target.value)}
          slotProps={{
            input: {
              startAdornment: (
                <InputAdornment position="start">
                  <SearchIcon fontSize="small" />
                </InputAdornment>
              ),
            },
            htmlInput: { "aria-label": "Filter companies" },
          }}
          sx={{ maxWidth: 360 }}
        />
        {waiting > 0 && (
          <Button disabled={researching} onClick={() => findPeople.mutate()}>
            Find people at {waiting} more
          </Button>
        )}
      </Stack>
      <Box component="ul" sx={{ m: 0, p: 0, listStyle: "none" }}>
        {visible.map((company, index) => (
          <CompanyRow key={company.id} company={company} delay={Math.min(index, 10) * 30} />
        ))}
      </Box>
      {dialog === "send" && <SendDialog onClose={() => setDialog(undefined)} />}
      {dialog === "recruiter" && (
        <RecruiterDialog role={role} onClose={() => setDialog(undefined)} />
      )}
    </Section>
  );
}

function CompanyRow({ company, delay }: { company: Company; delay: number }) {
  const [open, setOpen] = useState(false);
  const [included, setIncluded] = useState(company.included);
  const client = useQueryClient();
  const save = useMutation({
    mutationFn: api.includeCompany,
    onMutate: (change) => setIncluded(change.included),
    onError: () => setIncluded(company.included),
    onSettled: () => client.invalidateQueries({ queryKey: ["dashboard"] }),
  });

  return (
    <Box
      component="li"
      sx={{
        borderTop: `1px solid ${tone.outlineVariant}`,
        animation: riseIn(delay),
        opacity: included ? 1 : 0.55,
        transition: "opacity 200ms",
      }}
    >
      <Stack direction="row" spacing={{ xs: 1, sm: 1.5 }} sx={{ alignItems: "center", py: 1.5 }}>
        <Checkbox
          checked={included}
          onChange={(_, checked) => save.mutate({ id: company.id, included: checked })}
          slotProps={{ input: { "aria-label": `Email ${company.name}` } }}
        />
        <Avatar
          sx={{
            display: { xs: "none", sm: "flex" },
            bgcolor: tone.primaryContainer,
            color: tone.onPrimaryContainer,
          }}
        >
          {company.name[0]}
        </Avatar>
        <Box sx={{ flex: 1, minWidth: 0 }}>
          <Typography noWrap>
            <ExternalLink href={`https://${company.domain}`}>{company.name}</ExternalLink>
          </Typography>
          <Typography variant="body2" color="textSecondary" noWrap>
            {[company.sector, company.city].filter(Boolean).join(" · ")}
          </Typography>
        </Box>
        <Box sx={{ flex: 1, minWidth: 0, display: { xs: "none", md: "block" } }}>
          <Typography variant="body2" noWrap>
            {company.opening_url ? (
              <ExternalLink href={company.opening_url}>{company.opening}</ExternalLink>
            ) : (
              company.opening || company.fit_role
            )}
          </Typography>
          <Typography variant="body2" color="textSecondary">
            {company.opening ? "Open now" : "No opening listed"}
          </Typography>
        </Box>
        <Box sx={{ width: { sm: 104 }, flexShrink: 0, textAlign: "right" }}>
          <StatusChip status={company.status} />
        </Box>
        <IconButton
          aria-label={`Details for ${company.name}`}
          aria-expanded={open}
          onClick={() => setOpen(!open)}
        >
          <ExpandMoreIcon
            sx={{ rotate: open ? "180deg" : "0deg", transition: "rotate 250ms" }}
          />
        </IconButton>
      </Stack>
      <Collapse in={open} unmountOnExit>
        <Stack spacing={1} sx={{ pl: { xs: 2, sm: 13 }, pr: 2, pb: 2 }}>
          <Typography variant="body2" color="textSecondary">
            {company.reason}
          </Typography>
          {company.contacts.map((contact) => (
            <ContactLine key={contact.id} contact={contact} />
          ))}
        </Stack>
      </Collapse>
    </Box>
  );
}

function ContactLine({ contact }: { contact: Contact }) {
  return (
    <Stack direction="row" spacing={2} sx={{ alignItems: "center" }}>
      <Box sx={{ flex: 1, minWidth: 0 }}>
        <Typography variant="body2" noWrap>
          {contact.source_url ? (
            <ExternalLink href={contact.source_url}>{contact.name}</ExternalLink>
          ) : (
            contact.name
          )}
          {contact.title && (
            <Typography component="span" variant="body2" color="textSecondary">
              {` · ${contact.title}`}
            </Typography>
          )}
        </Typography>
        {contact.address && (
          <Typography variant="caption" color="textSecondary">
            {contact.address}
          </Typography>
        )}
      </Box>
      <StatusChip status={contact.status} />
    </Stack>
  );
}
