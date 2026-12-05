"use client";

import { motion } from "motion/react";
import { useEffect, useState } from "react";
import { CURS } from "@/lib/money";
import { useApp } from "@/lib/store";
import { createClient } from "@/lib/supabase/client";
import type { Currency } from "@/lib/types";
import { BankForm } from "./BankForm";
import { Logo } from "./Logo";

/** First sign-in after sign-up: create the investor profile row. */
export function NewProfile() {
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    (async () => {
      const sb = createClient();
      const { data } = await sb.auth.getUser();
      if (!data.user) return;
      const { error } = await sb.from("cp_profiles").insert({
        id: data.user.id, role: "inv", email: data.user.email, full_name: (data.user.user_metadata?.full_name as string) || data.user.email,
      });
      if (error) setErr(error.message); else window.location.reload();
    })();
  }, []);
  return (
    <div className="loading">
      <Logo size={80} intro float />
      <p className="muted">{err ?? "Preparando su cuenta…"}</p>
    </div>
  );
}

/** First sign-in: where payouts go (bank account, local or international) and display currency. */
export function Onboarding() {
  const { data, sb, refresh, setCurrency } = useApp();
  const finish = async () => {
    await sb.from("cp_profiles").update({ onboarded: true }).eq("id", data.me.id);
    await refresh();
  };
  return (
    <main className="auth">
      <div className="brand" style={{ marginBottom: 18 }}><Logo size={34} intro /><div>Coopropiña<small>Primer ingreso</small></div></div>
      <motion.div style={{ display: "grid", gap: 18 }} initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }}>
        <h1>¿A qué cuenta le pagamos?</h1>
        <p className="muted">Sus pagos mensuales se depositan en su cuenta bancaria, en el país que prefiera.</p>
        <label>Ver saldos en
          <select value={data.me.currency} onChange={(e) => setCurrency(e.target.value as Currency)}>
            {(Object.keys(CURS) as Currency[]).map((c) => <option key={c} value={c}>{CURS[c].n}</option>)}
          </select>
        </label>
        <BankForm submitLabel="Guardar y continuar" onSaved={finish}
          extra={<button className="btn clear" type="button" onClick={finish}>Más tarde</button>} />
      </motion.div>
    </main>
  );
}
