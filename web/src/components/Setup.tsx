"use client";

import { motion } from "motion/react";
import { useEffect, useState } from "react";
import { CURS } from "@/lib/money";
import { useApp } from "@/lib/store";
import { createClient } from "@/lib/supabase/client";
import type { Currency, Method } from "@/lib/types";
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
        id: data.user.id, role: "inv", full_name: (data.user.user_metadata?.full_name as string) || data.user.email,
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

const METHODS: { k: Method; t: string; d: string }[] = [
  { k: "remitly", t: "Remitly", d: "Depósito a su cuenta o retiro en efectivo, en su país." },
  { k: "cheque", t: "Cheque", d: "Emitido a su nombre y entregado en la oficina de la cooperativa." },
  { k: "transfer", t: "Transferencia bancaria", d: "A una cuenta a su nombre." },
];

/** First-time payout setup: method, beneficiary and display currency. */
export function Onboarding() {
  const { data, sb, refresh } = useApp();
  const allowed = METHODS.filter((m) => data.companies.some((c) => c.methods[m.k]));
  const [method, setMethod] = useState<Method>(allowed[0]?.k ?? "cheque");
  const [ben, setBen] = useState(data.me.full_name ?? "");
  const [cur, setCur] = useState<Currency>(data.me.currency);
  const [busy, setBusy] = useState(false);
  async function save(e: React.FormEvent) {
    e.preventDefault(); setBusy(true);
    await sb.from("cp_profiles").update({ payout_method: method, beneficiary: ben, currency: cur, onboarded: true }).eq("id", data.me.id);
    await refresh();
  }
  return (
    <main className="auth">
      <div className="brand" style={{ marginBottom: 18 }}><Logo size={34} intro /><div>Coopropiña<small>Primer ingreso</small></div></div>
      <motion.form onSubmit={save} style={{ display: "grid", gap: 18 }} initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }}>
        <h1>¿Cómo desea cobrar?</h1>
        <div className="choice" role="radiogroup">
          {allowed.map((m, i) => (
            <motion.label key={m.k} initial={{ opacity: 0, x: -16 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.1 + i * 0.08 }}>
              <input type="radio" name="m" checked={method === m.k} onChange={() => setMethod(m.k)} />
              <span><b>{m.t}</b><span className="muted small">{m.d}</span></span>
            </motion.label>
          ))}
        </div>
        <label>Beneficiario<input required value={ben} onChange={(e) => setBen(e.target.value)} /></label>
        <label>Ver saldos en
          <select value={cur} onChange={(e) => setCur(e.target.value as Currency)}>
            {(Object.keys(CURS) as Currency[]).map((c) => <option key={c} value={c}>{CURS[c].n}</option>)}
          </select>
        </label>
        <button className="btn block" disabled={busy}>{busy ? "Guardando…" : "Continuar"}</button>
        <p className="note">Puede cambiarlo cuando quiera en Perfil.</p>
      </motion.form>
    </main>
  );
}
