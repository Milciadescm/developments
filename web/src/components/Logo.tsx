"use client";

import { motion, useReducedMotion } from "motion/react";

const LEAVES = [
  "M31.5 28C27 24 22.5 22.5 18 23C22.5 20 28 21.5 31.5 28Z",
  "M32.5 28C37 24 41.5 22.5 46 23C41.5 20 36 21.5 32.5 28Z",
  "M31 28C27 20 23 15 17.5 11.5C24 12.5 29 18 31 28Z",
  "M33 28C37 20 41 15 46.5 11.5C40 12.5 35 18 33 28Z",
  "M32 28C29.5 19 30.5 10 32 2.5C33.5 10 34.5 19 32 28Z",
];
const spring = { type: "spring", stiffness: 260, damping: 14 } as const;

/** Shared gradients for every logo on the page. Render once, in the root layout. */
export function LogoDefs() {
  return (
    <svg width="0" height="0" style={{ position: "absolute" }} aria-hidden focusable="false">
      <defs>
        <radialGradient id="lgBody" cx="36%" cy="26%" r="82%">
          <stop offset="0" style={{ stopColor: "var(--b1)" }} /><stop offset=".5" style={{ stopColor: "var(--b2)" }} /><stop offset="1" style={{ stopColor: "var(--b3)" }} />
        </radialGradient>
        <linearGradient id="lgLeaf" x1="0" y1="1" x2="0" y2="0">
          <stop offset="0" style={{ stopColor: "var(--l3)" }} /><stop offset=".55" style={{ stopColor: "var(--l2)" }} /><stop offset="1" style={{ stopColor: "var(--l1)" }} />
        </linearGradient>
        <radialGradient id="lgSpec"><stop offset="0" stopColor="#fff" stopOpacity=".95" /><stop offset="1" stopColor="#fff" stopOpacity="0" /></radialGradient>
        <linearGradient id="lgSweep" x1="0" x2="1"><stop offset="0" stopColor="#fff" stopOpacity="0" /><stop offset=".5" stopColor="#fff" stopOpacity=".75" /><stop offset="1" stopColor="#fff" stopOpacity="0" /></linearGradient>
        <radialGradient id="lgShadow"><stop offset="0" stopColor="#000" stopOpacity=".35" /><stop offset="1" stopColor="#000" stopOpacity="0" /></radialGradient>
        <clipPath id="lgClip"><ellipse cx="32" cy="42" rx="14.5" ry="17" /></clipPath>
      </defs>
    </svg>
  );
}

/** Glossy 3D pineapple. `intro`: body pops in and the crown grows leaf by leaf. `float`: gentle hover. */
export function Logo({ size = 36, intro = false, float = false }: { size?: number; intro?: boolean; float?: boolean }) {
  const reduce = useReducedMotion();
  const play = intro && !reduce;
  return (
    <motion.svg
      className="lg" width={size} height={size} viewBox="0 0 64 64" aria-hidden
      animate={float && !reduce ? { y: [0, -8, 0] } : undefined}
      transition={float ? { duration: 5, repeat: Infinity, ease: "easeInOut", delay: 1.4 } : undefined}
      whileHover={reduce ? undefined : { rotate: [-4, 4, 0], transition: { duration: 0.6 } }}
    >
      <motion.ellipse cx="32" cy="60.6" rx="13" ry="2.6" fill="url(#lgShadow)"
        initial={play ? { opacity: 0, scaleX: 0.3 } : false} animate={{ opacity: 1, scaleX: 1 }} transition={{ duration: 0.9 }} />
      <g>
        {LEAVES.map((d, i) => (
          <motion.path key={i} d={d} fill="url(#lgLeaf)" stroke="#ffffff70" strokeWidth=".5"
            style={{ transformBox: "fill-box", transformOrigin: "50% 100%" }}
            initial={play ? { scaleY: 0, scaleX: 0.4, opacity: 0 } : false}
            animate={{ scaleY: 1, scaleX: 1, opacity: 1 }}
            transition={{ ...spring, delay: 0.45 + i * 0.09 }} />
        ))}
      </g>
      <motion.g style={{ transformBox: "fill-box", transformOrigin: "50% 100%" }}
        initial={play ? { scale: 0.2, y: 20, opacity: 0 } : false}
        animate={{ scale: 1, y: 0, opacity: 1 }} transition={spring}>
        <ellipse cx="32" cy="42" rx="14.5" ry="17" fill="url(#lgBody)" />
        <g clipPath="url(#lgClip)" fill="none" style={{ stroke: "var(--b3)" }} strokeWidth="1" opacity=".4">
          {[-3, -2, -1, 0, 1, 2, 3].map((k) => (
            <g key={k}><path d={`M${14 + k * 7} 24l24 38`} /><path d={`M${50 + k * 7} 24l-24 38`} /></g>
          ))}
        </g>
        <ellipse cx="25.5" cy="33" rx="5" ry="7.5" fill="url(#lgSpec)" transform="rotate(-24 25.5 33)" />
        <g clipPath="url(#lgClip)">
          <motion.rect x="2" y="20" width="10" height="46" fill="url(#lgSweep)" style={{ skewX: -18 }}
            animate={reduce ? undefined : { x: [0, 0, 64] }}
            transition={{ duration: 5, times: [0, 0.55, 1], repeat: Infinity, ease: "easeInOut", delay: 1.6 }} />
        </g>
        <ellipse cx="32" cy="42" rx="14.5" ry="17" fill="none" stroke="#fff" strokeOpacity=".3" strokeWidth=".6" />
      </motion.g>
    </motion.svg>
  );
}
