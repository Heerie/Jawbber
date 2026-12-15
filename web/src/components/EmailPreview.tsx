import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

import type { Template } from "../api";
import { tone } from "../theme";

/** An email as the recipient will see it. */
export function EmailPreview({ subject, body }: Template) {
  return (
    <Box sx={{ p: 2.5, borderRadius: "16px", bgcolor: tone.surfaceHigh }}>
      <Typography variant="subtitle1" gutterBottom>
        {subject || "No subject"}
      </Typography>
      <Typography variant="body2" sx={{ whiteSpace: "pre-wrap", color: "text.secondary" }}>
        {body}
      </Typography>
    </Box>
  );
}
