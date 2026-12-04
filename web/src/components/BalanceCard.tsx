"use client";

import { motion, useMotionTemplate, useMotionValue, useReducedMotion, useSpring } from "motion/react";
import Link from "next/link";
import type { ReactNode } from "react";
import { Count } from "./Count";

/** Glass balance card that tilts toward the pointer and catches a moving highlight. */
export function BalanceCard({ label, usd, format, alt, rows, actions }: {
  label: string; usd: number; format: (n: number) => string; alt?: string;
  rows: [string, string][]; actions?: { href: string; label: string; gold?: boolean }[]; children?: ReactNode;
}) {
  const reduce = useReducedMotion();
  const rx = useSpring(0, { stiffness: 150, damping: 18 });
  const ry = useSpring(0, { stiffness: 150, damping: 18 });
  const mx = useMotionValue(30), my = useMotionValue(0);
  const glow = useMotionTemplate`radial-gradient(400px 260px at ${mx}% ${my}%, #ffffff30, transparent 60%)`;
  const move = (e: React.PointerEvent<HTMLElement>) => {
    if (reduce || e.pointerType === "touch") return;
    const r = e.currentTarget.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
    ry.set((x - 0.5) * 10); rx.set((0.5 - y) * 8); mx.set(x * 100); my.set(y * 100);
  };
  const leave = () => { rx.set(0); ry.set(0); };
  const split = (s: string) => s.endsWith(" M") ? <>{s.slice(0, -2)} <em>M</em></> : s;
  return (
    <motion.section className="bal" aria-label={label}
      style={{ rotateX: rx, rotateY: ry, transformPerspective: 1000 }}
      initial={reduce ? false : { opacity: 0, y: 24, scale: 0.97 }}
      animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ type: "spring", stiffness: 120, damping: 16 }}
      onPointerMove={move} onPointerLeave={leave}>
      <motion.div aria-hidden style={{ position: "absolute", inset: 0, background: glow, pointerEvents: "none" }} />
      <div className="top"><span className="lab">{label}</span></div>
      <div className="big"><Count value={usd} format={(n) => split(format(n))} /></div>
      {alt && <div className="alt">{alt}</div>}
      <dl>{rows.map(([k, v]) => <FragmentRow key={k} k={k} v={v} />)}</dl>
      {actions && (
        <div className="acts">
          {actions.map((a) => (
            <Link key={a.href} href={a.href} className={`btn sm ${a.gold ? "gold" : "ghost"}`}>{a.label}</Link>
          ))}
        </div>
      )}
    </motion.section>
  );
}

function FragmentRow({ k, v }: { k: string; v: string }) {
  return <><dt>{k}</dt><dd>{v}</dd></>;
}
