"use client";

import { Logo } from "@/components/Logo";
import { Shell } from "@/components/Shell";
import { NewProfile } from "@/components/Setup";
import { AppProvider } from "@/lib/store";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <AppProvider
      fallback={<div className="loading"><Logo size={80} intro float /><p className="muted">Cargando su cuenta…</p></div>}
      onNoProfile={() => <NewProfile />}>
      <Shell>{children}</Shell>
    </AppProvider>
  );
}
