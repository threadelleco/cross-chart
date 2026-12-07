import type { NextConfig } from "next";

// GitHub Pages build (scripts/build-pages.sh): a static site where the Python backend runs in the
// browser (public/py). Set by the build script and the Pages workflow.
const browserBackend = process.env.NEXT_PUBLIC_BROWSER_BACKEND === "1";
const basePath = process.env.NEXT_PUBLIC_BASE_PATH ?? "";

const nextConfig: NextConfig = {
  // Keep the dev-only Next.js indicator away from the sidebar's backend status badge.
  devIndicators: { position: "bottom-right" },
  ...(browserBackend
    ? { output: "export", basePath, trailingSlash: true, images: { unoptimized: true } }
    : { cacheComponents: true, partialPrefetching: true }),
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
