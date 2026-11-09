import type { NextConfig } from "next";

function configuredApiOrigin(): string | null {
  const configured = process.env.SIMA_API_ORIGIN?.trim();
  if (!configured) return null;

  let target: URL;
  try {
    target = new URL(configured);
  } catch {
    throw new Error("SIMA_API_ORIGIN must be a valid origin URL.");
  }

  const localHost = ["127.0.0.1", "localhost", "[::1]"].includes(target.hostname);
  const isDevelopmentLoopback = process.env.NODE_ENV !== "production" &&
    target.protocol === "http:" && localHost;
  if (target.protocol !== "https:" && !isDevelopmentLoopback) {
    throw new Error("SIMA_API_ORIGIN must use HTTPS outside a local development loopback.");
  }
  if (target.username || target.password || target.pathname !== "/" || target.search || target.hash) {
    throw new Error("SIMA_API_ORIGIN must contain only a scheme, host, and optional port.");
  }
  return target.origin;
}

const apiOrigin = configuredApiOrigin();

const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  async rewrites() {
    if (!apiOrigin) return [];
    return [
      {
        source: "/api/auth/callback/zitadel",
        destination: apiOrigin + "/v1/auth/callback",
      },
      {
        source: "/v1/:path*",
        destination: apiOrigin + "/v1/:path*",
      },
    ];
  },
};

export default nextConfig;
