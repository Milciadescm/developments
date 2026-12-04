"use client";

import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { useEffect } from "react";

export function Modal({ open, onClose, title, children }: {
  open: boolean; onClose: () => void; title: string; children: React.ReactNode;
}) {
  const reduce = useReducedMotion();
  useEffect(() => {
    if (!open) return;
    const k = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [open, onClose]);
  return (
    <AnimatePresence>
      {open && (
        <motion.div style={{ position: "fixed", inset: 0, zIndex: 20, display: "grid", placeItems: "center", padding: 12,
          background: "#0008", backdropFilter: "blur(4px)" }}
          initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose}>
          <motion.div role="dialog" aria-modal aria-label={title} className="card"
            style={{ width: "min(520px, 94vw)", maxHeight: "90vh", overflow: "auto", background: "var(--glass2)" }}
            initial={reduce ? false : { y: 40, scale: 0.95, opacity: 0 }} animate={{ y: 0, scale: 1, opacity: 1 }}
            exit={{ y: 30, scale: 0.97, opacity: 0 }} transition={{ type: "spring", stiffness: 260, damping: 24 }}
            onClick={(e) => e.stopPropagation()}>
            <h2 style={{ marginBottom: 14 }}>{title}</h2>
            {children}
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

/** Stagger children into view. */
export function Stagger({ children, className }: { children: React.ReactNode; className?: string }) {
  const reduce = useReducedMotion();
  return (
    <motion.div className={className} initial="h" animate="v"
      variants={{ v: { transition: { staggerChildren: reduce ? 0 : 0.06 } } }}>
      {children}
    </motion.div>
  );
}
export const item = {
  h: { opacity: 0, y: 18 },
  v: { opacity: 1, y: 0, transition: { type: "spring", stiffness: 200, damping: 22 } },
} as const;

export const errMsg = (e: unknown) =>
  (e as { message?: string })?.message?.replace(/^.*?ERROR:\s*/, "") ?? "Algo salió mal";
