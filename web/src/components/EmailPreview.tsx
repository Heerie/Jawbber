import Paper from "@mui/material/Paper";
import Typography from "@mui/material/Typography";

import type { Template } from "../api";

/** An email as the recipient will see it. */
export function EmailPreview({ subject, body }: Template) {
  return (
    <Paper variant="outlined" sx={{ p: 2 }}>
      <Typography variant="subtitle2" gutterBottom>
        {subject}
      </Typography>
      <Typography variant="body2" sx={{ whiteSpace: "pre-wrap" }}>
        {body}
      </Typography>
    </Paper>
  );
}
