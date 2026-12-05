"use client";

import { AnimatePresence, motion } from "motion/react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { CURS } from "@/lib/money";
import { useApp } from "@/lib/store";
import type { Currency } from "@/lib/types";
import { Logo } from "./Logo";
import { navFor, todoCounts } from "./nav";
import { Onboarding } from "./Setup";

import { ROLE_LABEL as ROLE } from "./views/Ops";

export const DEMO = process.env.NEXT_PUBLIC_DEMO !== "0";

export function Shell({ children }: { children: React.ReactNode }) {
  const { data, setCurrency, sb, toastMsg } = useApp();
  const path = usePathname();
  const router = useRouter();
  const me = data.me;
  if (me.role === "inv" && !me.onboarded) return <Onboarding />;
  const nav = navFor(me, data.companies);
  const todo = todoCounts(data);
  const badge = (h: string) => todo[h] ? <i className="badge" aria-label={`${todo[h]} pendientes`}>{todo[h]}</i> : null;
  const company = data.companies.find((c) => c.id === me.company_id);
  const wide = me.role !== "inv";
  const signOut = async () => { await sb.auth.signOut(); router.replace("/login"); router.refresh(); };
  return (
    <>
      {DEMO && <div className="demo-bar" role="note">DEMO · sin dinero real · los pagos bancarios y cripto son simulados</div>}
      <header className="hdr">
        <div className={`in${wide ? " wide" : ""}`}>
          <Link href="/app" className="brand" style={{ textDecoration: "none", color: "inherit" }}>
            <Logo size={36} intro />
            <div>Coopropiña<small>{company?.name ?? ROLE[me.role]}</small></div>
          </Link>
          {wide && (
            <nav aria-label="Secciones">
              {nav.map((n) => <Link key={n.href} href={n.href} aria-current={path === n.href ? "page" : undefined}>{n.label}{badge(n.href)}</Link>)}
            </nav>
          )}
          <div className="seg" role="group" aria-label="Moneda">
            {(Object.keys(CURS) as Currency[]).map((c) => (
              <button key={c} type="button" aria-pressed={me.currency === c} onClick={() => setCurrency(c)}>{CURS[c].s}</button>
            ))}
          </div>
          <div className="who">{me.full_name}<br />{ROLE[me.role]}</div>
          <button className="btn sm ghost" type="button" onClick={signOut}>Salir</button>
        </div>
      </header>
      <main className={`wrap${wide ? " wide" : ""}`}>{children}</main>
      {(
        <nav className={`tabs${wide ? " mobile-only" : ""}`} aria-label="Navegación">
          <div className="in">
            {nav.map((n) => {
              const on = path === n.href;
              return (
                <Link key={n.href} href={n.href} aria-current={on ? "page" : undefined} style={{ position: "relative" }}>
                  {on && <motion.span layoutId="tab" className="tabpill" transition={{ type: "spring", stiffness: 380, damping: 30 }} />}
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden><path d={n.icon} /></svg>
                  {n.label}{badge(n.href)}
                </Link>
              );
            })}
          </div>
        </nav>
      )}
      <AnimatePresence>
        {toastMsg && (
          <motion.div className="toast on" role="status" style={{ x: "-50%" }}
            initial={{ y: 80, opacity: 0 }} animate={{ y: 0, opacity: 1 }} exit={{ y: 80, opacity: 0 }}>{toastMsg}</motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
