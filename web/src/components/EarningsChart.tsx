"use client";

import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { useState } from "react";
import type { MonthBar, UpItem } from "@/lib/calc";
import { mLong, mShort, thisMonth } from "@/lib/money";
import type { Fmt } from "@/lib/money";
import type { Payout, Farm, Cycle } from "@/lib/types";

/** Host-earnings style chart: solid bars = paid, glass bars with outline = upcoming. */
export function EarningsChart({ bars: all, payouts, up, farms, cycles, fmt }: {
  bars: MonthBar[]; payouts: Payout[]; up: UpItem[]; farms: Farm[]; cycles: Cycle[]; fmt: Fmt;
}) {
  const reduce = useReducedMotion();
  const now = thisMonth();
  // Six months on screen; arrows page through the rest.
  const [end, setEnd] = useState(all.length);
  const bars = all.slice(Math.max(0, end - 6), end);
  const [sel, setSel] = useState(() => all.find((b) => b.month === now)?.month ?? all[all.length - 1].month);
  const max = Math.max(1, ...bars.map((b) => b.paid + b.up)) * 1.15;
  const ticks = [max, max / 2, 0];
  const b = all.find((x) => x.month === sel)!;
  const farmOf = (p: Payout) => {
    const cy = cycles.find((c) => c.id === p.cycle_id);
    return farms.find((f) => f.id === cy?.farm_id)?.name ?? "—";
  };
  const paidRows = payouts.filter((p) => p.status !== "pending" && p.pay_month.slice(0, 7) === sel);
  const upRows = up.filter((u) => u.month === sel);
  return (
    <div className="card">
      <div className="ptitle">
        <h2>Resumen de pagos</h2>
        <span className="chip"><i style={{ background: "var(--p)" }} />Pagado <i style={{ boxShadow: "inset 0 0 0 2px var(--p)" }} />Próximo</span>
      </div>
      <div className="pgrid">
        <div />
        <div className="pbars" role="group" aria-label="Pagos por mes">
          {ticks.map((t, i) => <div key={i} className="gl" style={{ top: `${(1 - t / max) * 100}%` }} />)}
          {bars.map((x, i) => {
            const tot = x.paid + x.up, h = (tot / max) * 100;
            const showYr = i === 0 || x.month.endsWith("-01");
            return (
              <button key={x.month} type="button" className={`pcol${x.month === sel ? " on" : ""}`}
                aria-pressed={x.month === sel} aria-label={`${mLong(x.month)}: ${fmt.M(tot)}`} onClick={() => setSel(x.month)}>
                {showYr && <span className="yr">{x.month.slice(0, 4)}</span>}
                {tot > 0 && (
                  <motion.div className={`bar${x.up > 0 ? " up" : ""}`} style={{ height: `${h}%`, transformOrigin: "bottom" }}
                    initial={reduce ? false : { scaleY: 0 }} animate={{ scaleY: 1 }}
                    transition={{ type: "spring", stiffness: 140, damping: 15, delay: i * 0.04 }}
                    whileHover={reduce ? undefined : { scaleX: 1.06 }}>
                    {x.up > 0 && <i className="u" style={{ flex: x.up / tot }} />}
                    {x.paid > 0 && <i className="d" style={{ flex: x.paid / tot }} />}
                  </motion.div>
                )}
              </button>
            );
          })}
        </div>
        <div className="paxis">{ticks.map((t, i) => <span key={i} style={{ top: `${(1 - t / max) * 100}%` }}>{fmt.M(t)}</span>)}</div>
        <div className="pnav">
          <button type="button" className="arrow" aria-label="Meses anteriores" disabled={end <= 6} onClick={() => setEnd(Math.max(6, end - 6))}>‹</button>
          <div className="ms">{bars.map((x) => (
          <button key={x.month} type="button" aria-pressed={x.month === sel} onClick={() => setSel(x.month)}>{mShort(x.month + "-01")}</button>
        ))}</div>
          <button type="button" className="arrow" aria-label="Meses siguientes" disabled={end >= all.length} style={{ justifySelf: "end" }} onClick={() => setEnd(Math.min(all.length, end + 6))}>›</button>
        </div>
      </div>

      <AnimatePresence mode="wait">
        <motion.div key={sel} className="mcard" initial={reduce ? false : { opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} transition={{ duration: 0.25 }}>
          <div className="top">
            <h3 style={{ textTransform: "capitalize" }}>{mLong(sel + "-01")}</h3>
            <div className="row"><span className="k"><i className="dotp" />Pagado</span><b>{fmt.M(b.paid)}</b></div>
            <div className="row"><span className="k"><i className="dotu" />Próximo</span><b>{fmt.M(b.up)}</b></div>
            <div className="row tot"><span className="k">Total</span><b>{fmt.M(b.paid + b.up)}</b></div>
          </div>
          {(paidRows.length > 0 || upRows.length > 0) && (
            <details open>
              <summary>Detalle</summary>
              <div className="body">
                {paidRows.map((p) => (
                  <div className="li" key={p.id}><span>{farmOf(p)} · {p.method === "remitly" ? "Remitly" : p.method === "cheque" ? "Cheque" : "Transferencia"}</span><b>{fmt.M(p.amount)}</b></div>
                ))}
                {upRows.map((u, i) => (
                  <div className="li" key={i}><span>{u.farm.name} · {u.kind === "pending" ? "programado" : u.kind === "verified" ? "verificado, por distribuir" : "estimado, en verificación"}</span><b>{fmt.M(u.amount)}</b></div>
                ))}
              </div>
            </details>
          )}
        </motion.div>
      </AnimatePresence>
    </div>
  );
}
