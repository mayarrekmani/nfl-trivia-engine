import type { NextConfig } from "next";

// The e2e run builds its own copy (pointing at its own API port) into a separate directory.
const config: NextConfig = { distDir: process.env.NEXT_DIST_DIR ?? ".next",
  // NFL Roulette was retired; old links go home
  redirects: async () => [{ source: "/wheels", destination: "/", permanent: false }],
};

export default config;
