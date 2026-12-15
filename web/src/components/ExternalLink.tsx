import Link from "@mui/material/Link";
import type { ReactNode } from "react";

export function ExternalLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <Link href={href} target="_blank" rel="noreferrer" underline="hover">
      {children}
    </Link>
  );
}
