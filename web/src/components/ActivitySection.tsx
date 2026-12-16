import MailOutlineIcon from "@mui/icons-material/MailOutlined";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useState, type ReactNode } from "react";

import { api, type Email, type Reply } from "../api";
import { useBusy, useStartJob } from "../hooks";
import { tone } from "../theme";
import { Section } from "./Section";
import { StatusChip } from "./StatusChip";

const SHOWN = 8;
const formatter = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" });
const when = (iso: string) => formatter.format(new Date(iso));

/** Step four: what was sent, what bounced, and who wrote back. */
export function ActivitySection({ emails, replies }: { emails: Email[]; replies: Reply[] }) {
  const [all, setAll] = useState(false);
  const check = useStartJob<void>(api.checkInbox);
  const busy = useBusy("mail");

  return (
    <Section
      title="Activity"
      description="Bounces are checked as soon as a batch ends. When someone at a company replies, Jawbber stops emailing that company."
      action={
        <Button
          variant="outlined"
          startIcon={<MailOutlineIcon />}
          disabled={busy}
          onClick={() => check.mutate()}
        >
          Check inbox
        </Button>
      }
    >
      {replies.length > 0 && (
        <Stack spacing={1}>
          {replies.map((reply) => (
            <Row
              key={reply.message_id}
              primary={`${reply.company}: ${reply.subject}`}
              secondary={`${reply.sender} · ${when(reply.received_at)}`}
              end={
                reply.automatic ? (
                  <Chip size="small" variant="outlined" label="Automatic" />
                ) : (
                  <StatusChip status="replied" />
                )
              }
            />
          ))}
        </Stack>
      )}
      {emails.length === 0 ? (
        <Typography variant="body2" color="textSecondary">
          Nothing sent yet.
        </Typography>
      ) : (
        <Stack spacing={1}>
          {(all ? emails : emails.slice(0, SHOWN)).map((email) => (
            <Row
              key={email.id}
              primary={`${email.company} · ${email.recipient}`}
              secondary={`${email.address} · ${when(email.sent_at)}`}
              end={<StatusChip status={email.status} />}
            />
          ))}
          {emails.length > SHOWN && (
            <Button onClick={() => setAll(!all)} sx={{ alignSelf: "flex-start" }}>
              {all ? "Show fewer" : `Show all ${emails.length}`}
            </Button>
          )}
        </Stack>
      )}
    </Section>
  );
}

interface RowProps {
  primary: string;
  secondary: string;
  end: ReactNode;
}

function Row({ primary, secondary, end }: RowProps) {
  return (
    <Stack
      direction="row"
      spacing={2}
      sx={{ alignItems: "center", px: 2, py: 1.25, borderRadius: "12px", bgcolor: tone.surfaceHigh }}
    >
      <Box sx={{ flex: 1, minWidth: 0 }}>
        <Typography variant="body2" noWrap>
          {primary}
        </Typography>
        <Typography variant="caption" color="textSecondary" noWrap component="p">
          {secondary}
        </Typography>
      </Box>
      {end}
    </Stack>
  );
}
