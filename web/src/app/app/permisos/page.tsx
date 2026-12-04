"use client";

import { Permits } from "@/components/views/Shared";
import { useApp } from "@/lib/store";

export default function Page() {
  if (useApp().data.me.role === "inv") return <p className="card empty">Sin acceso.</p>;
  return <Permits />;
}
