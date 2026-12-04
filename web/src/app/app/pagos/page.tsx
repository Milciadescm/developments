"use client";

import { Ledger } from "@/components/views/Admin";
import { useApp } from "@/lib/store";

export default function Page() {
  if (useApp().data.me.role !== "admin") return <p className="card empty">Sin acceso.</p>;
  return <Ledger />;
}
