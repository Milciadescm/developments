"use client";

import { RequestsPage } from "@/components/views/Requests";
import { useApp } from "@/lib/store";

export default function Page() {
  if (useApp().data.me.role === "inv") return <p className="card empty">Sin acceso.</p>;
  return <RequestsPage />;
}
