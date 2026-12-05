'use client';
import { Suspense, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import Logo from '@/components/Logo';
import { backend, IS_DEMO, plain } from '@/lib/data';
import { useSession } from '@/lib/session';

export default function Page() { return <Suspense><Entrar /></Suspense>; }

function Entrar() {
  const router = useRouter(), next = useSearchParams().get('next') || '/', { refresh } = useSession();
  const [mode, setMode] = useState<'in' | 'up'>('in'), [name, setName] = useState(''), [email, setEmail] = useState(''), [pw, setPw] = useState(''), [phone, setPhone] = useState('');
  const [err, setErr] = useState(''), [busy, setBusy] = useState(false);
  const go = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setErr('');
    try { mode === 'in' ? await backend.signIn(email, pw) : await backend.signUp(name, email, pw, phone); await refresh(); router.push(next); }
    catch (x) { setErr(plain(x)); }
    setBusy(false);
  };
  const ok = email.includes('@') && pw.length >= (IS_DEMO ? 1 : 8) && (mode === 'in' || name.trim().length >= 2);
  return (
    <div className="wrap" style={{ maxWidth: 440, paddingTop: 40 }}>
      <form onSubmit={go} className="card" style={{ padding: 24, display: 'grid', gap: 14 }}>
        <Logo size={34} />
        <h1 style={{ fontSize: 28 }}>{mode === 'in' ? 'Bienvenido de vuelta' : 'Crea tu cuenta'}</h1>
        <p className="sub" style={{ margin: 0 }}>Busca, alquila o invierte con título verificado. ¿Agente o prestamista? Actívalo luego desde Mi cuenta.</p>
        {mode === 'up' && <label className="field">Nombre completo<input value={name} onChange={e => setName(e.target.value)} autoComplete="name" /></label>}
        <label className="field">Correo<input type="email" value={email} onChange={e => setEmail(e.target.value)} autoComplete="email" /></label>
        {mode === 'up' && <label className="field">WhatsApp (opcional)<input type="tel" value={phone} onChange={e => setPhone(e.target.value)} placeholder="809 555 0000" autoComplete="tel" /></label>}
        <label className="field">Contraseña<input type="password" value={pw} onChange={e => setPw(e.target.value)} autoComplete={mode === 'in' ? 'current-password' : 'new-password'} />{mode === 'up' && <span className="sub small" style={{ fontWeight: 400 }}>Mínimo 8 caracteres.</span>}</label>
        {err && <p className="err" role="alert">{err}</p>}
        <button className="btn block" disabled={!ok || busy}>{mode === 'in' ? 'Entrar' : 'Crear cuenta'}</button>
        <button type="button" className="btn soft block" onClick={() => { setMode(mode === 'in' ? 'up' : 'in'); setErr(''); }}>{mode === 'in' ? '¿Nuevo en Milo? Crear cuenta' : 'Ya tengo cuenta'}</button>
        {IS_DEMO && <p className="sub small" style={{ margin: 0 }}>Modo demostración: cualquier correo entra y nada sale de este navegador.</p>}
        <p className="sub small" style={{ margin: 0 }}>Al continuar aceptas los términos de uso y la política de privacidad de Milo (Ley 172-13).</p>
      </form>
    </div>
  );
}
