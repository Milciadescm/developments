/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  images: { unoptimized: true },
  // Shared-element transitions between a listing card and its page (React <ViewTransition>).
  experimental: { viewTransition: true },
};
export default nextConfig;
