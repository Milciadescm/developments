"use client";

import { AdminHome } from "@/components/views/Admin";
import { CoopHome } from "@/components/views/Coop";
import { InvestorHome } from "@/components/views/Investor";
import { useApp } from "@/lib/store";

export default function Home() {
  const { data } = useApp();
  if (data.me.role === "admin") return <AdminHome />;
  if (data.me.role === "coop") return <CoopHome />;
  return <InvestorHome />;
}
