/** @type {import('next').NextConfig} */
const nextConfig = {
  // ── Output ──────────────────────────────────────────────────────────────────
  output: "standalone",

  // ── Filesystem performance ───────────────────────────────────────────────────
  // Set NEXT_DIST_DIR in .env.local to a short path (e.g. C:/ueie-next-cache)
  // to redirect the build cache and eliminate the "slow filesystem" warning.
  distDir: process.env.NEXT_DIST_DIR ?? ".next",

  // ── Compiler performance ─────────────────────────────────────────────────────
  // Remove console.log/debug calls in production builds — keeps bundle smaller
  // and avoids leaking debug info to end users.
  compiler: {
    removeConsole: process.env.NODE_ENV === "production"
      ? { exclude: ["error", "warn"] }
      : false,
  },

  // ── Package import optimisation ──────────────────────────────────────────────
  // Tree-shake icon libraries so only the icons actually imported are bundled.
  // Without this, lucide-react includes every icon (~1 MB) in the chunk.
  experimental: {
    optimizePackageImports: [
      "lucide-react",
      "@radix-ui/react-avatar",
      "@radix-ui/react-dropdown-menu",
      "@radix-ui/react-select",
      "@radix-ui/react-dialog",
      "@radix-ui/react-tabs",
      "framer-motion",
    ],
  },

  // ── Security headers ────────────────────────────────────────────────────────
  async headers() {
    return [
      {
        source: "/(.*)",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "X-XSS-Protection", value: "1; mode=block" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          {
            key: "Permissions-Policy",
            value: "camera=(), microphone=(), geolocation=()",
          },
        ],
      },
    ];
  },

  // ── API proxy rewrites ───────────────────────────────────────────────────────
  // In production on Vercel, all /api/* requests are proxied to the Railway
  // backend. This means:
  //   1. No CORS issues — the request comes from Vercel's servers, not the
  //      browser directly.
  //   2. NEXT_PUBLIC_API_BASE_URL can be set to /api/v1 (a relative path)
  //      rather than a full Railway URL, which never changes between deploys.
  //   3. Even if NEXT_PUBLIC_API_BASE_URL is misconfigured, auth will still
  //      hit the correct backend via the rewrite.
  //
  // Set RAILWAY_BACKEND_URL in Vercel env vars to the Railway service URL,
  // e.g. https://ueie-intelligence.up.railway.app
  // In local dev this block is skipped (no RAILWAY_BACKEND_URL set).
  async rewrites() {
    const railwayUrl = process.env.RAILWAY_BACKEND_URL;
    if (!railwayUrl) return [];
    return [
      {
        source: "/api/:path*",
        destination: `${railwayUrl.replace(/\/+$/, "")}/api/:path*`,
      },
      {
        source: "/health",
        destination: `${railwayUrl.replace(/\/+$/, "")}/health`,
      },
    ];
  },

  // ── Images ──────────────────────────────────────────────────────────────────
  images: {
    remotePatterns: [],
  },

  // ── Build-time environment exposure ─────────────────────────────────────────
  env: {
    NEXT_PUBLIC_API_BASE_URL: process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1",
    NEXT_PUBLIC_APP_URL: process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000",
  },
};

export default nextConfig;
