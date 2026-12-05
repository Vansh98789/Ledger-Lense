import type { NextConfig } from "next";

// Render Static Site deploys set STATIC_EXPORT=true to build plain HTML/JS
// into ./out. Next.js cannot combine Cache Components / partial prefetching
// (both PPR-based) with `output: "export"`, so they are off in that mode only.
// Local dev and `next start` are unaffected.
const isStaticExport = process.env.STATIC_EXPORT === "true";

const nextConfig: NextConfig = {
  // trailingSlash emits /auth/signin/index.html, which any static host serves
  // at /auth/signin without needing rewrite rules.
  ...(isStaticExport
    ? { output: "export" as const, trailingSlash: true }
    : {}),
  cacheComponents: !isStaticExport,
  partialPrefetching: !isStaticExport,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
