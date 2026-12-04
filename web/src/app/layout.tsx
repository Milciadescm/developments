import type { Metadata, Viewport } from "next";
import { LogoDefs } from "@/components/Logo";
import "./globals.css";

export const metadata: Metadata = {
  title: "Coopropiña",
  description: "Certificados sobre metros cuadrados de producción agrícola: piña, carne y leche.",
};
export const viewport: Viewport = { width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es" data-brand="gy">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="" />
        {/* eslint-disable-next-line @next/next/no-page-custom-font */}
        <link href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
      </head>
      <body>
        <LogoDefs />
        {children}
      </body>
    </html>
  );
}
