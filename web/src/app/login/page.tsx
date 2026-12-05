"use client";

import { motion } from "motion/react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Logo } from "@/components/Logo";
import { createClient } from "@/lib/supabase/client";

const DEMO_USERS: [string, string][] = [
  ["Inversionista", "inversionista@example.com"], ["Productor", "productor@example.com"],
  ["Cooperativa", "coopropina@example.com"], ["Banco", "banco@example.com"], ["Administración", "admin@example.com"],
];

export default function Login() {
  const router = useRouter();
  const [mode, setMode] = useState<"in" | "up">("in");
  const [email, setEmail] = useState("");
  const [pw, setPw] = useState("");
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setMsg(null);
    const sb = createClient();
    const res = mode === "in"
      ? await sb.auth.signInWithPassword({ email, password: pw })
      : await sb.auth.signUp({ email, password: pw, options: { data: { full_name: name } } });
    setBusy(false);
    if (res.error) { setMsg(res.error.message === "Invalid login credentials" ? "Correo o contraseña incorrectos." : res.error.message); return; }
    if (!res.data.session) { setMsg("Le enviamos un correo para confirmar su cuenta."); return; }
    router.replace("/app");
    router.refresh();
  }

  return (
    <main className="auth" style={{ justifyContent: "center", gap: 18 }}>
      <motion.div style={{ display: "grid", placeItems: "center" }} initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <Logo size={96} intro float />
      </motion.div>
      <h1 style={{ textAlign: "center" }}>{mode === "in" ? "Bienvenido de nuevo" : "Abra su cuenta"}</h1>
      <div className="seg" role="group" aria-label="Acceso" style={{ alignSelf: "center" }}>
        <button type="button" aria-pressed={mode === "in"} onClick={() => setMode("in")}>Iniciar sesión</button>
        <button type="button" aria-pressed={mode === "up"} onClick={() => setMode("up")}>Crear cuenta</button>
      </div>
      <motion.form layout className="card" onSubmit={submit} style={{ display: "grid", gap: 14 }}>
        {mode === "up" && (
          <label>Nombre completo<input required value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" /></label>
        )}
        <label>Correo<input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" /></label>
        <label>Contraseña<input required type="password" minLength={8} value={pw} onChange={(e) => setPw(e.target.value)}
          autoComplete={mode === "in" ? "current-password" : "new-password"} /></label>
        {msg && <p className="err" role="alert">{msg}</p>}
        <button className="btn block" disabled={busy}>{busy ? "Un momento…" : mode === "in" ? "Entrar" : "Crear cuenta"}</button>
      </motion.form>
      <p className="note">Las cuentas nuevas entran como inversionistas. Administración asigna los demás roles.</p>
      {process.env.NEXT_PUBLIC_DEMO !== "0" && mode === "in" && (
        <div className="card" style={{ display: "grid", gap: 8 }}>
          <b>Cuentas de demostración</b>
          <span className="muted small">Toque un rol para llenar el correo. La contraseña se entrega aparte.</span>
          <div className="tags">
            {DEMO_USERS.map(([r, e]) => <button key={e} type="button" className="btn sm ghost" onClick={() => setEmail(e)}>{r}</button>)}
          </div>
        </div>
      )}
    </main>
  );
}
