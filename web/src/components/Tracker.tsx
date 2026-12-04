"use client";

import { motion, useReducedMotion } from "motion/react";

export type Step = { label: string; note?: string; done: boolean };

/** Progress tracker: completed steps glow, the line fills up to the current step. */
export function Tracker({ steps, compact = false }: { steps: Step[]; compact?: boolean }) {
  const reduce = useReducedMotion();
  const cur = steps.findIndex((s) => !s.done);
  const reached = cur === -1 ? steps.length - 1 : cur;
  const pct = steps.length > 1 ? (reached / (steps.length - 1)) * 100 : 100;
  return (
    <div className={`trk${compact ? " sm" : ""}`} role="list" aria-label="Progreso" style={{ "--n": steps.length } as React.CSSProperties}>
      <div className="trk-line" aria-hidden>
        <motion.i initial={reduce ? false : { width: 0 }} animate={{ width: `${pct}%` }}
          transition={{ duration: 1.1, ease: [0.2, 0.8, 0.2, 1], delay: 0.2 }} />
      </div>
      {steps.map((s, i) => {
        const st = s.done ? "done" : i === cur ? "now" : "todo";
        return (
          <div key={s.label} className={`trk-step ${st}`} role="listitem" aria-current={st === "now" ? "step" : undefined}>
            <motion.span className="trk-dot" initial={reduce ? false : { scale: 0 }} animate={{ scale: 1 }}
              transition={{ type: "spring", stiffness: 320, damping: 16, delay: 0.15 + i * 0.12 }}>
              {s.done ? "✓" : i + 1}
            </motion.span>
            <b>{s.label}</b>
            {s.note && !compact && <span className="muted small">{s.note}</span>}
          </div>
        );
      })}
    </div>
  );
}
