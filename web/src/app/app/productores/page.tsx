"use client";

import { Producers } from "@/components/views/Ops";
import { useApp } from "@/lib/store";

export default function Page() {
  if (useApp().data.me.role !== "coop") return <p className="card empty">Sin acceso.</p>;
  return <Producers />;
}
