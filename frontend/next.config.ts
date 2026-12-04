import path from "node:path";
import type { NextConfig } from "next";

// AD-2: nettleseren snakker bare med Next.js; /api/* videresendes til FastAPI.
// BACKEND_URL settes bare av Docker-oppsettet (backend-containeren); den leses når appen bygges.
const BACKEND = process.env.BACKEND_URL || "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  // Spine: cacheComponents er slått av (og partialPrefetching krever det, så den er fjernet).
  cacheComponents: false,
  // Playwright og README bruker 127.0.0.1; uten dette blokkeres dev-ressurser (HMR) derfra.
  allowedDevOrigins: ["127.0.0.1"],
  experimental: {
    // Standard er 30 000 ms, kortere enn budsjettet i AD-20.
    proxyTimeout: 90_000,
  },
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${BACKEND}/api/:path*`,
      },
    ];
  },
  turbopack: {
    // Repo-roten har også en package-lock.json (concurrently); frontend/ er prosjektroten.
    root: path.join(__dirname),
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
