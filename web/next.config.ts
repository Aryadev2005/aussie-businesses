import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // The JSON demo configs are read at build/request time from /data
  outputFileTracingIncludes: { "/api/chat": ["./data/businesses/**"] },
};

export default nextConfig;
