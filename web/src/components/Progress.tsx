import Card from "@mui/material/Card";
import CardContent from "@mui/material/CardContent";
import Grid from "@mui/material/Grid";
import Typography from "@mui/material/Typography";

import type { Company, Status } from "../api";

/** How many companies have got to each step. */
export function Progress({ companies }: { companies: Company[] }) {
  const count = (...statuses: Status[]) =>
    companies.filter((company) => statuses.includes(company.status)).length;
  const steps = {
    Found: companies.length,
    Emailed: companies.length - count("new"),
    Delivered: count("delivered", "replied"),
    Replied: count("replied"),
  };
  return (
    <Grid container spacing={2}>
      {Object.entries(steps).map(([label, value]) => (
        <Grid key={label} size={{ xs: 6, sm: 3 }}>
          <Card>
            <CardContent sx={{ "&:last-child": { pb: 2 } }}>
              <Typography variant="body2" color="textSecondary">
                {label}
              </Typography>
              <Typography variant="h4" component="p">
                {value}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      ))}
    </Grid>
  );
}
