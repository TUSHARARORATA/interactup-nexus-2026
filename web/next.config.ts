import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  /* config options here */
  cacheComponents: true,
  partialPrefetching: true,
  // Builds a small self-contained server folder, used by the Dockerfile for Cloud Run.
  output: "standalone",
};

export default nextConfig;
