/** @type {import('next').NextConfig} */
const nextConfig = {
  // ── Output ──────────────────────────────────────────────────────────────────
  // "standalone" bundles only the files needed to run the app, which is what
  // Vercel uses internally. Keeping it here makes local Docker builds and any
  // self-hosted deployment mirrors the Vercel behaviour exactly.
  output: "standalone",

  // ── Security headers ────────────────────────────────────────────────────────
  // Applied at the CDN/edge level by Vercel in addition to the backend's own
  // SecurityHeadersMiddleware, so both the HTML shell and every API route are
  // covered without depending on the other service being reachable.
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

  // ── Images ──────────────────────────────────────────────────────────────────
  images: {
    // Add remote hostnames here if you serve images from an external CDN or
    // the Railway backend. Empty by default — all images are local.
    remotePatterns: [],
  },

  // ── Build-time environment exposure ─────────────────────────────────────────
  // NEXT_PUBLIC_* variables are inlined at build time. Explicit listing here
  // documents the contract; Next.js picks them up automatically from the
  // environment — this block is a no-op at runtime, purely documentation.
  env: {
    NEXT_PUBLIC_API_BASE_URL: process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1",
    NEXT_PUBLIC_APP_URL: process.env.NEXT_PUBLIC_APP_URL ?? "http://localhost:3000",
  },
};

export default nextConfig;
