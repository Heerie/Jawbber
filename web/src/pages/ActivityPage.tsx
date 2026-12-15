import MailIcon from "@mui/icons-material/Mail";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import List from "@mui/material/List";
import ListItem from "@mui/material/ListItem";
import ListItemText from "@mui/material/ListItemText";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import Typography from "@mui/material/Typography";

import { api, type Email, type Reply } from "../api";
import { Section } from "../components/Section";
import { StatusChip } from "../components/StatusChip";
import { useBusy, useDashboard, useStartJob } from "../hooks";

const formatter = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" });
const dateTime = (iso: string) => formatter.format(new Date(iso));

export function ActivityPage() {
  const data = useDashboard();
  if (!data) return null;
  return (
    <>
      <Replies replies={data.replies} />
      <Emails emails={data.emails} />
    </>
  );
}

function Replies({ replies }: { replies: Reply[] }) {
  const check = useStartJob<void>(api.checkInbox);
  const busy = useBusy();
  return (
    <Section
      title="Replies"
      description="Once a person at a company replies, Jawbber stops emailing that company."
      action={
        <Button
          variant="outlined"
          startIcon={<MailIcon />}
          disabled={busy}
          onClick={() => check.mutate()}
        >
          Check inbox
        </Button>
      }
    >
      {replies.length === 0 && <Typography color="textSecondary">No replies yet.</Typography>}
      <List disablePadding>
        {replies.map((reply) => (
          <ListItem
            key={reply.message_id}
            disableGutters
            secondaryAction={reply.automatic && <Chip size="small" label="Automatic" />}
          >
            <ListItemText
              primary={`${reply.company}: ${reply.subject}`}
              secondary={`${reply.sender}, ${dateTime(reply.received_at)}`}
            />
          </ListItem>
        ))}
      </List>
    </Section>
  );
}

function Emails({ emails }: { emails: Email[] }) {
  return (
    <Section
      title="Emails"
      description="An email counts as delivered if it hasn't bounced after an hour."
    >
      {emails.length === 0 ? (
        <Typography color="textSecondary">Nothing sent yet.</Typography>
      ) : (
        <TableContainer sx={{ maxHeight: 600 }}>
          <Table size="small" stickyHeader>
            <TableHead>
              <TableRow>
                <TableCell>Sent</TableCell>
                <TableCell>Company</TableCell>
                <TableCell>Recipient</TableCell>
                <TableCell>Address</TableCell>
                <TableCell>Status</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {emails.map((email) => (
                <TableRow key={email.id}>
                  <TableCell>{dateTime(email.sent_at)}</TableCell>
                  <TableCell>{email.company}</TableCell>
                  <TableCell>{email.recipient}</TableCell>
                  <TableCell>{email.address}</TableCell>
                  <TableCell>
                    <StatusChip status={email.status} />
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      )}
    </Section>
  );
}
