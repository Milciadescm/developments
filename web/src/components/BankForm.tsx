"use client";

import { useState } from "react";
import { useApp } from "@/lib/store";
import type { BankAccount, Method } from "@/lib/types";
import { errMsg } from "./Modal";

const COUNTRIES: [string, string][] = [
  ["DO", "República Dominicana"], ["CR", "Costa Rica"], ["PA", "Panamá"], ["US", "Estados Unidos"],
  ["ES", "España"], ["MX", "México"], ["CO", "Colombia"], ["OT", "Otro"],
];

/** Payout bank account, local or international. Saved to cp_bank_accounts (visible to owner and Administración). */
export function BankForm({ onSaved, submitLabel = "Guardar cuenta", extra }: {
  onSaved?: () => void; submitLabel?: string; extra?: React.ReactNode;
}) {
  const { data, sb, refresh, toast } = useApp();
  const methods = (["local", "intl"] as Method[]).filter((m) => data.companies.some((c) => c.methods[m]));
  const b = data.bank;
  const [kind, setKind] = useState<Method>(b?.kind ?? methods[0] ?? "local");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function save(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const row: BankAccount = {
      owner: data.me.id, kind,
      holder: String(fd.get("holder")).trim(), bank: String(fd.get("bank")).trim(),
      country: kind === "local" ? "DO" : String(fd.get("country")),
      account_type: kind === "local" ? (fd.get("type") as "ahorro" | "corriente") : null,
      account_number: String(fd.get("number")).replace(/\s/g, ""),
      swift: kind === "intl" ? String(fd.get("swift")).trim().toUpperCase() : null,
      currency: fd.get("currency") as BankAccount["currency"],
    };
    if (kind === "intl" && !/^[A-Z0-9]{8}([A-Z0-9]{3})?$/.test(row.swift ?? "")) { setErr("El código SWIFT/BIC tiene 8 u 11 caracteres."); return; }
    setBusy(true); setErr(null);
    const { error } = await sb.from("cp_bank_accounts").upsert({ ...row, updated_at: new Date().toISOString() });
    setBusy(false);
    if (error) { setErr(errMsg(error)); return; }
    toast("Cuenta bancaria guardada"); await refresh(); onSaved?.();
  }

  return (
    <form className="form" onSubmit={save} key={kind}>
      {methods.length > 1 && (
        <div className="choice full" role="radiogroup" aria-label="Tipo de cuenta" style={{ gridTemplateColumns: "1fr 1fr" }}>
          <label><input type="radio" checked={kind === "local"} onChange={() => setKind("local")} />
            <span><b>Local</b><span className="muted small">Banco en República Dominicana</span></span></label>
          <label><input type="radio" checked={kind === "intl"} onChange={() => setKind("intl")} />
            <span><b>Internacional</b><span className="muted small">Cualquier país, vía SWIFT</span></span></label>
        </div>
      )}
      <label className="full">Titular de la cuenta<input name="holder" required defaultValue={b?.holder ?? data.me.full_name ?? ""} autoComplete="name" /></label>
      <label>Banco<input name="bank" required defaultValue={b?.kind === kind ? b.bank : ""} placeholder={kind === "local" ? "Banco Popular, BHD, Banreservas…" : "Nombre del banco"} /></label>
      {kind === "local" ? (
        <label>Tipo de cuenta<select name="type" defaultValue={b?.account_type ?? "ahorro"}>
          <option value="ahorro">Ahorro</option><option value="corriente">Corriente</option></select></label>
      ) : (
        <label>País del banco<select name="country" defaultValue={b?.kind === "intl" ? b.country : "US"}>
          {COUNTRIES.filter(([k]) => k !== "DO").map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></label>
      )}
      <label>{kind === "local" ? "Número de cuenta" : "IBAN o número de cuenta"}
        <input name="number" required inputMode={kind === "local" ? "numeric" : "text"} defaultValue={b?.kind === kind ? b.account_number : ""} autoComplete="off" /></label>
      {kind === "intl" && <label>SWIFT / BIC<input name="swift" required defaultValue={b?.swift ?? ""} placeholder="8 u 11 caracteres" autoComplete="off" /></label>}
      <label>Moneda de la cuenta<select name="currency" defaultValue={b?.currency ?? (kind === "local" ? "DOP" : "USD")}>
        <option value="DOP">Pesos RD$</option><option value="USD">Dólares US$</option>
        {kind === "intl" && <><option value="EUR">Euros €</option><option value="CRC">Colones ₡</option></>}
      </select></label>
      {err && <p className="err full" role="alert">{err}</p>}
      <div className="acts full">{extra}<button className="btn" disabled={busy}>{busy ? "Guardando…" : submitLabel}</button></div>
      <p className="note full" style={{ textAlign: "left" }}>Solo usted y Administración ven estos datos. Los pagos internacionales pueden tener cargos del banco intermediario.</p>
    </form>
  );
}
