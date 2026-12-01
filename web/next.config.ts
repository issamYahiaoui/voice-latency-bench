import type { NextConfig } from "next";

// Static export to web/out, served by Cloudflare Workers static assets (wrangler.jsonc).
const nextConfig: NextConfig = {
  output: "export",
  turbopack: {
    root: import.meta.dirname,
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
