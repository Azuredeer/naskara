import type { NextConfig } from "next";

// Browser hanya berbicara dengan origin web; /api/* diteruskan ke FastAPI sehingga cookie sesi
// tetap first-party (SameSite=Lax) tanpa CORS. Nilai dibaca saat build.
const API_ORIGIN = process.env.API_ORIGIN ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  output: "standalone",
  cacheComponents: true,
  partialPrefetching: true,
  poweredByHeader: false,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_ORIGIN}/api/:path*` }];
  },
};

export default nextConfig;
