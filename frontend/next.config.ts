import type { NextConfig } from "next";

// The e2e run builds its own copy (pointing at its own API port) into a separate directory.
const config: NextConfig = { distDir: process.env.NEXT_DIST_DIR ?? ".next",
  // NFL Roulette was retired; old links go home. Milestones are now rounds inside Statistical Roulette.
  // Ultimate folded into Collection, History into Hall of Fame.
  redirects: async () => [{ source: "/wheels", destination: "/", permanent: false }, { source: "/milestones", destination: "/roulette", permanent: false },
    { source: "/ultimate", destination: "/collection", permanent: false }, { source: "/squad", destination: "/season", permanent: false }, { source: "/history", destination: "/hall?tab=history", permanent: false }],
};

export default config;
