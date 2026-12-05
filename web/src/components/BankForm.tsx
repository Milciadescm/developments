"use client";

import { useState } from "react";
import { NETWORKS } from "@/lib/rails";
import { useApp } from "@/lib/store";
import type { BankAccount, Method, Network } from "@/lib/types";
import { errMsg } from "./Modal";

const COUNTRIES: [string, string][] = [
  ["DO", "República Dominicana"], ["CR", "Costa Rica"], ["PA", "Panamá"], ["US", "Estados Unidos"],
  ["ES", "España"], ["MX", "México"], ["CO", "Colombia"], ["OT", "Otro"],
];
const KINDS: [Method, string, string][] = [
  ["local", "Local", "Banco en República Dominicana"],
  ["intl", "Internacional", "Cualquier país, vía SWIFT"],
  ["crypto", "Cripto", "USDC, USDT o Bitcoin"],
];
const ASSET: Record<Network, BankAccount["currency"]> = {
  btc: "BTC", lightning: "BTC", usdt_trc20: "USDT", usdc_polygon: "USDC", usdc_solana: "USDC",
};
/** Loose format checks so typos are caught; the demo never sends funds. */
const ADDR: Record<Network, [RegExp, string]> = {
  btc: [/^(bc1|[13])[a-zA-HJ-NP-Z0-9]{25,62}$/, "Una dirección Bitcoin empieza con bc1, 1 o 3."],
  lightning: [/^([^@\s]+@[^@\s]+\.[a-z]{2,}|lnurl[a-z0-9]+)$/i, "Use una Lightning Address (nombre@dominio) o un LNURL."],
  usdt_trc20: [/^T[1-9A-HJ-NP-Za-km-z]{33}$/, "Una dirección Tron empieza con T y tiene 34 caracteres."],
  usdc_polygon: [/^0x[a-fA-F0-9]{40}$/, "Una dirección Polygon empieza con 0x y tiene 42 caracteres."],
  usdc_solana: [/^[1-9A-HJ-NP-Za-km-z]{32,44}$/, "Una dirección Solana tiene de 32 a 44 caracteres."],
};

/** Payout account: bank (local or international) or crypto wallet. Saved to cp_bank_accounts (owner, bank and Administración can read). */
export function BankForm({ onSaved, submitLabel = "Guardar cuenta", extra }: {
  onSaved?: () => void; submitLabel?: string; extra?: React.ReactNode;
}) {
  const { data, sb, refresh, toast } = useApp();
  const methods = (["local", "intl", "crypto"] as Method[]).filter((m) => data.companies.some((c) => c.methods[m]));
  const b = data.bank;
  const [kind, setKind] = useState<Method>(b?.kind ?? methods[0] ?? "local");
  const [net, setNet] = useState<Network>(b?.network ?? "usdc_solana");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function save(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    const number = String(fd.get("number")).trim().replace(kind === "crypto" ? /\s/g : /[\s-]/g, "");
    const row: BankAccount = kind === "crypto" ? {
      owner: data.me.id, kind, network: net, holder: String(fd.get("holder")).trim(),
      bank: String(fd.get("bank")).trim() || "Billetera propia", country: "OT", account_type: null,
      account_number: number, swift: null, currency: ASSET[net],
    } : {
      owner: data.me.id, kind, network: null,
      holder: String(fd.get("holder")).trim(), bank: String(fd.get("bank")).trim(),
      country: kind === "local" ? "DO" : String(fd.get("country")),
      account_type: kind === "local" ? (fd.get("type") as "ahorro" | "corriente") : null,
      account_number: number,
      swift: kind === "intl" ? String(fd.get("swift")).trim().toUpperCase() : null,
      currency: fd.get("currency") as BankAccount["currency"],
    };
    if (kind === "intl" && !/^[A-Z0-9]{8}([A-Z0-9]{3})?$/.test(row.swift ?? "")) { setErr("El código SWIFT/BIC tiene 8 u 11 caracteres."); return; }
    if (kind === "crypto" && !ADDR[net][0].test(number)) { setErr(ADDR[net][1]); return; }
    setBusy(true); setErr(null);
    const { error } = await sb.from("cp_bank_accounts").upsert({ ...row, updated_at: new Date().toISOString() });
    setBusy(false);
    if (error) { setErr(errMsg(error)); return; }
    toast(kind === "crypto" ? "Billetera guardada" : "Cuenta bancaria guardada"); await refresh(); onSaved?.();
  }

  const same = b?.kind === kind;
  return (
    <form className="form" onSubmit={save} key={kind}>
      {methods.length > 1 && (
        <div className="choice full" role="radiogroup" aria-label="Tipo de cuenta" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 150px), 1fr))" }}>
          {KINDS.filter(([k]) => methods.includes(k)).map(([k, t, d]) => (
            <label key={k}><input type="radio" checked={kind === k} onChange={() => setKind(k)} />
              <span><b>{t}</b><span className="muted small">{d}</span></span></label>
          ))}
        </div>
      )}
      <label className="full">Titular<input name="holder" required defaultValue={b?.holder ?? data.me.full_name ?? ""} autoComplete="name" /></label>
      {kind === "crypto" ? <>
        <label>Red<select value={net} onChange={(e) => setNet(e.target.value as Network)}>
          {NETWORKS.map((n) => <option key={n.key} value={n.key}>{n.name}</option>)}</select></label>
        <label>Billetera o exchange (opcional)<input name="bank" defaultValue={same ? b.bank : ""} placeholder="Ledger, Binance, Strike…" /></label>
        <label className="full">{net === "lightning" ? "Lightning Address o LNURL" : "Dirección de la billetera"}
          <input name="number" required defaultValue={same && b.network === net ? b.account_number : ""} autoComplete="off" spellCheck={false}
            style={{ fontFamily: "ui-monospace, monospace" }} /></label>
        <p className="note full" style={{ textAlign: "left" }}>Revise la red: un envío a una dirección de otra red se pierde. Recomendado: USDC en Solana o Polygon (dólar digital, comisión de centavos).</p>
      </> : <>
        <label>Banco<input name="bank" required defaultValue={same ? b.bank : ""} placeholder={kind === "local" ? "Banco Popular, BHD, Banreservas…" : "Nombre del banco"} /></label>
        {kind === "local" ? (
          <label>Tipo de cuenta<select name="type" defaultValue={b?.account_type ?? "ahorro"}>
            <option value="ahorro">Ahorro</option><option value="corriente">Corriente</option></select></label>
        ) : (
          <label>País del banco<select name="country" defaultValue={b?.kind === "intl" ? b.country : "US"}>
            {COUNTRIES.filter(([k]) => k !== "DO").map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></label>
        )}
        <label>{kind === "local" ? "Número de cuenta" : "IBAN o número de cuenta"}
          <input name="number" required inputMode={kind === "local" ? "numeric" : "text"} defaultValue={same ? b.account_number : ""} autoComplete="off" /></label>
        {kind === "intl" && <label>SWIFT / BIC<input name="swift" required defaultValue={b?.swift ?? ""} placeholder="8 u 11 caracteres" autoComplete="off" /></label>}
        <label>Moneda de la cuenta<select name="currency" defaultValue={same ? b.currency : kind === "local" ? "DOP" : "USD"}>
          <option value="DOP">Pesos RD$</option><option value="USD">Dólares US$</option>
          {kind === "intl" && <><option value="EUR">Euros €</option><option value="CRC">Colones ₡</option></>}
        </select></label>
      </>}
      {err && <p className="err full" role="alert">{err}</p>}
      <div className="acts full">{extra}<button className="btn" disabled={busy}>{busy ? "Guardando…" : submitLabel}</button></div>
      <p className="note full" style={{ textAlign: "left" }}>Solo usted, el banco custodio y Administración ven estos datos.{kind === "intl" ? " Los pagos internacionales pueden tener cargos del banco intermediario." : ""}</p>
    </form>
  );
}

/** One-line description of a payout account. */
export function accountLine(b: BankAccount) {
  if (b.kind === "crypto") {
    const n = NETWORKS.find((x) => x.key === b.network);
    return `${n?.name ?? "Cripto"} · ${b.account_number.slice(0, 6)}…${b.account_number.slice(-4)}`;
  }
  return `${b.bank} •••• ${b.account_number.slice(-4)}`;
}
