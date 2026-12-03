import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone", // what web/Dockerfile runs
  cacheComponents: true,
  partialPrefetching: true,
};

export default nextConfig;
