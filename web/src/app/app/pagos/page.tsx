"use client";

import { Ledger } from "@/components/views/Admin";
import { useApp } from "@/lib/store";

export default function Page() {
  const r = useApp().data.me.role;
  if (r !== "admin" && r !== "bank") return <p className="card empty">Sin acceso.</p>;
  return <Ledger />;
}
