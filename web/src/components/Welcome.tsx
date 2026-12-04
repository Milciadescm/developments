"use client";

import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import Link from "next/link";
import { useState } from "react";
import { Logo } from "./Logo";

const SLIDES = [
  ["Su dinero, sembrado en metros cuadrados", "Certificados sobre piña, carne y leche de cooperativas como Asopropimopla."],
  ["Cada ciclo, a la vista", "Producción, ingresos y costos verificados antes de cada pago."],
  ["Cobre en su cuenta bancaria", "Local o internacional. Su saldo en millones de pesos, dólares o colones."],
];

function Stage({ i }: { i: number }) {
  const reduce = useReducedMotion();
  if (i === 0) return <div className="stage"><Logo size={200} intro float /></div>;
  if (i === 1) return (
    <div className="stage">
      <div className="minibars">
        {[0.45, 0.62, 0.38, 0.8, 0.7, 0.95].map((h, k) => (
          <motion.div key={k} className={`bar${k > 3 ? " up" : ""}`} style={{ height: `${h * 100}%`, width: 42, transformOrigin: "bottom" }}
            initial={reduce ? false : { scaleY: 0 }} animate={{ scaleY: 1 }}
            transition={{ type: "spring", stiffness: 120, damping: 12, delay: k * 0.08 }}>
            <i className={k > 3 ? "u" : "d"} style={{ flex: 1 }} />
          </motion.div>
        ))}
      </div>
    </div>
  );
  return (
    <div className="stage">
      <motion.div className="bal minicard" initial={reduce ? false : { rotateX: 40, rotateY: -30, opacity: 0 }}
        animate={{ rotateX: 16, rotateY: -16, opacity: 1 }} transition={{ type: "spring", stiffness: 80, damping: 12 }}>
        <span className="lab">Saldo actual</span>
        <div className="big">RD$0.00</div>
        <div className="alt">Pagos a su banco · local o internacional</div>
      </motion.div>
    </div>
  );
}

export function Welcome() {
  const [i, setI] = useState(0);
  const reduce = useReducedMotion();
  const last = i === SLIDES.length - 1;
  return (
    <main className="auth">
      <div className="brand" style={{ margin: "0 0 18px" }}><Logo size={34} /><div>Coopropiña<small>Certificados agro</small></div></div>
      <AnimatePresence mode="wait">
        <motion.div key={i} className="slide" style={{ flex: 1, padding: 0 }}
          initial={reduce ? false : { opacity: 0, x: 40 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -40 }}
          transition={{ duration: 0.35, ease: [0.2, 0.8, 0.2, 1] }}
          drag={reduce ? false : "x"} dragConstraints={{ left: 0, right: 0 }}
          onDragEnd={(_, d) => { if (d.offset.x < -60 && !last) setI(i + 1); if (d.offset.x > 60 && i > 0) setI(i - 1); }}>
          <Stage i={i} />
          <h1>{SLIDES[i][0]}</h1>
          <p className="muted">{SLIDES[i][1]}</p>
        </motion.div>
      </AnimatePresence>
      <div className="dots" aria-hidden>{SLIDES.map((_, k) => <i key={k} className={k === i ? "on" : ""} />)}</div>
      {last
        ? <Link className="btn block" href="/login">Comenzar</Link>
        : <button className="btn block" type="button" onClick={() => setI(i + 1)}>Siguiente</button>}
      <Link className="btn clear block" href="/login" style={{ marginTop: 8 }}>Ya tengo cuenta</Link>
      <p className="note" style={{ marginTop: 12 }}>Emisor: sociedad en Panamá (S.A. en constitución). Rendimientos estimados, no garantizados.</p>
    </main>
  );
}
