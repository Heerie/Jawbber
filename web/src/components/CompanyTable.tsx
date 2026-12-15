import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import GroupAddIcon from "@mui/icons-material/GroupAdd";
import SendIcon from "@mui/icons-material/Send";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Checkbox from "@mui/material/Checkbox";
import Collapse from "@mui/material/Collapse";
import IconButton from "@mui/material/IconButton";
import Stack from "@mui/material/Stack";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { api, type Company } from "../api";
import { useBusy, useStartJob } from "../hooks";
import { ExternalLink } from "./ExternalLink";
import { Section } from "./Section";
import { SendDialog } from "./SendDialog";
import { StatusChip } from "./StatusChip";

export function CompanyTable({ companies }: { companies: Company[] }) {
  const [filter, setFilter] = useState("");
  const [reviewing, setReviewing] = useState(false);
  const findPeople = useStartJob<void>(api.findPeople);
  const busy = useBusy();

  const waiting = companies.filter((company) => company.included && !company.researched).length;
  const wanted = filter.trim().toLowerCase();
  const visible = companies.filter(({ name, city, sector, opening, fit_role }) =>
    `${name} ${city} ${sector} ${opening} ${fit_role}`.toLowerCase().includes(wanted),
  );

  return (
    <Section
      title="Companies"
      description="Untick any you don't want to email."
      action={
        <Stack direction="row" sx={{ flexWrap: "wrap", gap: 1 }}>
          <TextField
            type="search"
            label="Filter"
            value={filter}
            onChange={(event) => setFilter(event.target.value)}
            sx={{ width: 160 }}
          />
          <Button
            variant={waiting ? "contained" : "outlined"}
            startIcon={<GroupAddIcon />}
            disabled={busy || waiting === 0}
            onClick={() => findPeople.mutate()}
          >
            Find people
          </Button>
          <Button
            variant={waiting ? "outlined" : "contained"}
            startIcon={<SendIcon />}
            disabled={busy}
            onClick={() => setReviewing(true)}
          >
            Review and send
          </Button>
        </Stack>
      }
    >
      <TableContainer>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell padding="checkbox">Email</TableCell>
              <TableCell>Company</TableCell>
              <TableCell>Role</TableCell>
              <TableCell>City</TableCell>
              <TableCell align="right">Contacts</TableCell>
              <TableCell>Status</TableCell>
              <TableCell padding="checkbox" />
            </TableRow>
          </TableHead>
          <TableBody>
            {visible.map((company) => (
              <CompanyRow key={company.id} company={company} />
            ))}
          </TableBody>
        </Table>
      </TableContainer>
      {reviewing && <SendDialog onClose={() => setReviewing(false)} />}
    </Section>
  );
}

function CompanyRow({ company }: { company: Company }) {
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
    <>
      <TableRow hover sx={{ "& > td": { borderBottom: 0 } }}>
        <TableCell padding="checkbox">
          <Checkbox
            checked={included}
            onChange={(_, checked) => save.mutate({ id: company.id, included: checked })}
            slotProps={{ input: { "aria-label": `Email ${company.name}` } }}
          />
        </TableCell>
        <TableCell>
          <ExternalLink href={`https://${company.domain}`}>{company.name}</ExternalLink>
          <Typography variant="body2" color="textSecondary">
            {company.sector}
          </Typography>
        </TableCell>
        <TableCell>
          {company.opening_url ? (
            <ExternalLink href={company.opening_url}>{company.opening}</ExternalLink>
          ) : (
            company.opening || company.fit_role
          )}
          <Typography variant="body2" color="textSecondary">
            {company.opening ? "Open now" : "No opening listed"}
          </Typography>
        </TableCell>
        <TableCell>{company.city}</TableCell>
        <TableCell align="right">{company.contacts.length}</TableCell>
        <TableCell>
          <StatusChip status={company.status} />
        </TableCell>
        <TableCell padding="checkbox">
          <IconButton
            aria-label={`Details for ${company.name}`}
            aria-expanded={open}
            onClick={() => setOpen(!open)}
          >
            <ExpandMoreIcon sx={{ rotate: open ? "180deg" : "0deg", transition: "rotate 0.2s" }} />
          </IconButton>
        </TableCell>
      </TableRow>
      <TableRow>
        <TableCell colSpan={7} sx={{ py: 0 }}>
          <Collapse in={open} unmountOnExit>
            <CompanyDetails company={company} />
          </Collapse>
        </TableCell>
      </TableRow>
    </>
  );
}

function CompanyDetails({ company }: { company: Company }) {
  return (
    <Box sx={{ pl: 6, pb: 2 }}>
      <Typography variant="body2" gutterBottom>
        {company.reason}
      </Typography>
      <Table size="small">
        <TableBody>
          {company.contacts.map((contact) => (
            <TableRow key={contact.id}>
              <TableCell>
                {contact.source_url ? (
                  <ExternalLink href={contact.source_url}>{contact.name}</ExternalLink>
                ) : (
                  contact.name
                )}
              </TableCell>
              <TableCell>{contact.title}</TableCell>
              <TableCell>{contact.address}</TableCell>
              <TableCell align="right">
                <StatusChip status={contact.status} />
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </Box>
  );
}
