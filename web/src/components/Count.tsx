"use client";

import { animate, useReducedMotion } from "motion/react";
import { useEffect, useRef, useState, type ReactNode } from "react";

/** Counts a USD amount up from its previous value and renders it through `format`. */
export function Count({ value, format }: { value: number; format: (n: number) => ReactNode }) {
  const reduce = useReducedMotion();
  const [v, setV] = useState(reduce ? value : 0);
  const prev = useRef(reduce ? value : 0);
  useEffect(() => {
    if (reduce) { setV(value); return; }
    const c = animate(prev.current, value, { duration: 1.1, ease: [0.2, 0.8, 0.2, 1], onUpdate: setV });
    prev.current = value;
    return () => c.stop();
  }, [value, reduce]);
  return <>{format(v)}</>;
}
