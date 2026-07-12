import type { NextConfig } from "next";

// The product frontend is a source-free public layer. It reads bundled local_demo fixtures and
// optionally the backend API (NEXT_PUBLIC_CODETRIALS_API); it never proxies raw data.
const nextConfig: NextConfig = {
  reactStrictMode: true,
  turbopack: {
    root: __dirname,
  },
};

export default nextConfig;
