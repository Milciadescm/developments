import type { Metadata, Viewport } from 'next';
import './globals.css';
import Shell from '@/components/Shell';
import { SessionProvider } from '@/lib/session';

export const metadata: Metadata = {
  title: 'Milo · Propiedades y negocios en República Dominicana',
  description: 'Compra, alquila o invierte con título verificado. Negocios en venta con sus números.',
  manifest: '/manifest.webmanifest',
  appleWebApp: { capable: true, title: 'Milo', statusBarStyle: 'default' },
};
export const viewport: Viewport = { width: 'device-width', initialScale: 1, themeColor: '#1F4FD8', viewportFit: 'cover' };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es">
      <body><SessionProvider><Shell>{children}</Shell></SessionProvider></body>
    </html>
  );
}
