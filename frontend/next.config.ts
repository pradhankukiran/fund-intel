import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Smaller runtime image when deployed via Docker.
  output: "standalone",
  // Next's default "no telemetry" is respected via NEXT_TELEMETRY_DISABLED=1 in Dockerfile.
};

export default nextConfig;
