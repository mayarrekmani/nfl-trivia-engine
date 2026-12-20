import type { NextConfig } from "next";

// The e2e run builds its own copy (pointing at its own API port) into a separate directory.
const config: NextConfig = { distDir: process.env.NEXT_DIST_DIR ?? ".next" };

export default config;
