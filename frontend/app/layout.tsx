import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "NFL Trivia Engine",
  description: "A trivia game that asks NFL questions generated from real nflverse data.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
