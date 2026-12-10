import { networkInterfaces } from "node:os";

const useDemoProxy = process.env.NEXT_PUBLIC_API_BASE_URL === "/api";

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  devIndicators: false,
  allowedDevOrigins: useDemoProxy
    ? Object.values(networkInterfaces())
        .flat()
        .filter((address) => address?.family === "IPv4")
        .map((address) => address.address)
    : undefined,
  async rewrites() {
    if (!useDemoProxy) return [];

    const origin = process.env.LASTMILE_DEMO_API_ORIGIN ?? "http://127.0.0.1:8000";
    return [
      { source: "/api/health", destination: `${origin}/health` },
      ...["users", "logistics", "financial", "gamification", "assistant"].map((service) => ({
        source: `/api/${service}/v1.0/:path*`,
        destination: `${origin}/${service}/v1.0/:path*`,
      })),
    ];
  },
};

export default nextConfig;
