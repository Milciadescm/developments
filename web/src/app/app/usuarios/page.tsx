"use client";

import { Users } from "@/components/views/Ops";
import { useApp } from "@/lib/store";

export default function Page() {
  if (useApp().data.me.role !== "admin") return <p className="card empty">Sin acceso.</p>;
  return <Users />;
}
