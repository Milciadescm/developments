"use client";

import { useParams } from "next/navigation";
import { FarmDetail } from "@/components/views/Ops";

export default function Page() {
  const { id } = useParams<{ id: string }>();
  return <FarmDetail id={id} />;
}
