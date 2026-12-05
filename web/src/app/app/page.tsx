"use client";

import { AdminHome } from "@/components/views/Admin";
import { CoopHome } from "@/components/views/Coop";
import { InvestorHome } from "@/components/views/Investor";
import { BankHome, ProducerHome } from "@/components/views/Ops";
import { useApp } from "@/lib/store";

export default function Home() {
  const { data } = useApp();
  if (data.me.role === "admin") return <AdminHome />;
  if (data.me.role === "coop") return <CoopHome />;
  if (data.me.role === "prod") return <ProducerHome />;
  if (data.me.role === "bank") return <BankHome />;
  return <InvestorHome />;
}
