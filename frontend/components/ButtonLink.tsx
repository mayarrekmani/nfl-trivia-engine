"use client";
import Link, { useLinkStatus } from "next/link";
import type { ComponentProps } from "react";

function Pending() {
  return useLinkStatus().pending ? <span className="pending" role="status"><span className="sr-only">Loading</span></span> : null;
}

/** Every in-app link that is not part of the navigation: a design-system button. */
export default function ButtonLink({ variant = "ghost", className = "", children, ...link }: ComponentProps<typeof Link> & { variant?: "primary" | "ghost" | "quiet" }) {
  return (
    <Link className={`btn ${variant === "primary" ? "" : variant} ${className}`} {...link}>
      {children}<Pending />
    </Link>
  );
}
