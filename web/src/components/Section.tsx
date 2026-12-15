import Card from "@mui/material/Card";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import type { ReactNode } from "react";

import { riseIn } from "../theme";

interface SectionProps {
  title: string;
  description?: ReactNode;
  action?: ReactNode;
  children?: ReactNode;
}

/** A titled card: the building block of every page. */
export function Section({ title, description, action, children }: SectionProps) {
  return (
    <Card component="section" sx={{ p: { xs: 2.5, sm: 3 }, animation: riseIn() }}>
      <Stack spacing={2.5}>
        <Stack
          direction={{ xs: "column", sm: "row" }}
          sx={{ justifyContent: "space-between", alignItems: { sm: "center" }, gap: 2 }}
        >
          <div>
            <Typography variant="h2">{title}</Typography>
            {description && (
              <Typography variant="body2" color="textSecondary" sx={{ mt: 0.5 }}>
                {description}
              </Typography>
            )}
          </div>
          {action}
        </Stack>
        {children}
      </Stack>
    </Card>
  );
}
