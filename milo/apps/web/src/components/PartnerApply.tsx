'use client';
// "Hazte agente" / "Hazte prestamista": choose how Milo is paid from each deal, Standard or Premium,
// and the details the partner desk needs. Joining costs nothing up front.
import { useState } from 'react';
import { backend, plain } from '@/lib/data';
import type { PartnerKind, PartnerStatus } from '@/lib/types';

const ZONES = ['Piantini', 'Naco', 'Evaristo Morales', 'Bella Vista', 'Serrallés', 'Arroyo Hondo', 'Zona Colonial', 'Gazcue', 'Santiago', 'Punta Cana', 'Las Terrenas', 'La Romana'];

const PRO = {
  agent: { name: 'Agente Pro', perDay: 1, perks: ['Insignia Pro en tu perfil y tus anuncios', 'Primero en la fila para compradores que Milo refiere en tus zonas', 'Estadísticas de cada anuncio: vistas, guardados, visitas', 'Perfil destacado en tus zonas'] },
  lender: { name: 'Prestamista Pro', perDay: 1.5, perks: ['Insignia Pro en tus ofertas', 'Primero en "Cómo se paga" de los anuncios', 'Solicitudes precalificadas antes que el resto', 'Estadísticas de solicitudes y desembolsos'] },
} as const;

const LABEL: Record<PartnerStatus['status'], string> = { available: '', submitted: 'Solicitud enviada', in_review: 'En revisión', approved: 'Aprobado', active: 'Activo', rejected: 'No aprobada' };

export default function PartnerApply({ kind, status, onDone }: { kind: PartnerKind; status: PartnerStatus; onDone: () => void }) {
  const [open, setOpen] = useState(false), [premium, setPremium] = useState(false), [accept, setAccept] = useState(false);
  const [zones, setZones] = useState<string[]>([]), [license, setLicense] = useState(''), [agency, setAgency] = useState('');
  const [legal, setLegal] = useState(''), [rnc, setRnc] = useState(''), [ltype, setLtype] = useState<'persona' | 'empresa'>('empresa'), [max, setMax] = useState(''), [basis, setBasis] = useState('lender_amount');
  const [busy, setBusy] = useState(false), [err, setErr] = useState('');
  const agent = kind === 'agent', pro = PRO[kind];

  if (status.status !== 'available' && status.status !== 'rejected') {
    return (
      <div className="card" style={{ padding: 18, display: 'grid', gap: 8 }}>
        <span style={{ display: 'flex', justifyContent: 'space-between', gap: 8, alignItems: 'center' }}><b style={{ fontSize: 18 }}>{agent ? 'Agente' : 'Prestamista'}</b>
          <span className={status.status === 'active' ? 'pill green' : 'pill amber'}>{LABEL[status.status]}</span></span>
        <span className="sub">Plan: {status.premium ? pro.name + ` (US$${pro.perDay.toFixed(2)} al día)` : 'Estándar'}{status.plan === 'lender_closing_fees' ? ' · Milo cobra 30% de tus gastos de cierre' : status.plan === 'lender_amount' ? ' · Milo cobra 0.5% de cada préstamo' : ''}.</span>
        <span className="sub small">{status.status === 'active' ? (status.premium ? 'Pro se cobra cada día desde tu billetera; si queda en cero, se pausa solo.' : 'Puedes pasar a Pro cuando quieras.')
          : agent ? 'Te pediremos tu cédula y, si la tienes, tu licencia o carnet de agente. Respondemos en 1 a 2 días hábiles.' : 'Te pediremos RNC, estatutos y origen de fondos. Respondemos en 2 a 3 días hábiles.'}</span>
      </div>
    );
  }

  const submit = async () => {
    setBusy(true); setErr('');
    const details = agent ? { zones, license_no: license || undefined, agency: agency || undefined, premium }
      : { legal_name: legal, rnc: rnc || undefined, lender_type: ltype, max_amount: Number(max.replace(/,/g, '')) || 0, premium };
    try { await backend.applyAsPartner(kind, agent ? 'agent_standard' : basis, details); setOpen(false); onDone(); } catch (e) { setErr(plain(e)); }
    setBusy(false);
  };

  return (
    <div className="card" style={{ padding: 18, display: 'grid', gap: 10, alignContent: 'start' }}>
      <b style={{ fontSize: 18 }}>{agent ? 'Hazte agente' : 'Hazte prestamista'}</b>
      <span className="sub">{agent ? 'Publica para tus clientes y recibe compradores de Milo.' : 'Ofrece hipotecas y préstamos a los compradores de Milo, con tasa anual total publicada.'}</span>
      <span className="okbox" style={{ fontSize: 14 }}>Unirte no cuesta nada por adelantado. {agent ? 'Milo cobra su parte del negocio cerrado: 1% del precio si el negocio es tuyo (1.5% si Milo te refiere el comprador), tomado del 5% de comisión. Te quedas con 4% (o 3.5%).' : 'Milo cobra cuando desembolsas a un cliente de Milo, según el plan que elijas abajo.'}</span>
      {status.status === 'rejected' && <span className="err">Tu solicitud anterior no fue aprobada{status.notes ? ': ' + status.notes : ''}. Puedes volver a solicitar.</span>}
      {!open ? <button className="btn ghost" onClick={() => setOpen(true)}>Ver planes y solicitar</button> : <>
        {agent ? <>
          <div className="field">Zonas donde trabajas<div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>{ZONES.map(z =>
            <button key={z} className="chip" aria-pressed={zones.includes(z)} onClick={() => setZones(zones.includes(z) ? zones.filter(x => x !== z) : [...zones, z])}>{z}</button>)}</div></div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
            <label className="field">Licencia o carnet (opcional)<input value={license} onChange={e => setLicense(e.target.value)} /></label>
            <label className="field">Inmobiliaria (opcional)<input value={agency} onChange={e => setAgency(e.target.value)} /></label>
          </div>
        </> : <>
          <label className="field">Nombre legal<input value={legal} onChange={e => setLegal(e.target.value)} placeholder="Préstamos Caribe SRL" /></label>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
            <label className="field">RNC o cédula<input value={rnc} onChange={e => setRnc(e.target.value)} /></label>
            <label className="field">Monto máximo por préstamo (US$)<input inputMode="decimal" value={max} onChange={e => setMax(e.target.value)} placeholder="80,000" /></label>
          </div>
          <div className="field">Prestas como<div style={{ display: 'flex', gap: 8 }}>{(['empresa', 'persona'] as const).map(x => <button key={x} className="chip" aria-pressed={ltype === x} onClick={() => setLtype(x)}>{x === 'empresa' ? 'Empresa' : 'Persona física'}</button>)}</div></div>
          <div className="field">Cómo cobra Milo, de cada préstamo
            {([['lender_amount', '0.5% del monto desembolsado', 'Mínimo US$100 por préstamo. Ej.: préstamo de US$80,000 → US$400.'], ['lender_closing_fees', '30% de tus gastos de cierre', 'Mínimo US$100. Ej.: cobras US$1,500 de cierre → US$450.']] as const).map(([k, n, d]) =>
              <button key={k} role="radio" aria-checked={basis === k} className="plan" onClick={() => setBasis(k)}><b>{n}</b><span className="sub small">{d}</span></button>)}
          </div>
        </>}
        <div className="field">Tu plan
          <button role="radio" aria-checked={!premium} className="plan" onClick={() => setPremium(false)}>
            <span style={{ display: 'flex', justifyContent: 'space-between' }}><b>Estándar</b><b>US$0 al mes</b></span>
            <span className="sub small">Pagas solo cuando cierras un negocio, como se explica arriba.</span></button>
          <button role="radio" aria-checked={premium} className="plan" onClick={() => setPremium(true)}>
            <span style={{ display: 'flex', justifyContent: 'space-between' }}><b>{pro.name}</b><b>US${pro.perDay.toFixed(2)} al día</b></span>
            <span className="sub small">Unos US${Math.round(pro.perDay * 30)} al mes, desde tu billetera. Además de lo que cobra Milo por negocio. Pausas cuando quieras.</span>
            <ul>{pro.perks.map(p => <li key={p}>{p}</li>)}</ul></button>
        </div>
        <label style={{ display: 'flex', gap: 10, alignItems: 'flex-start', fontSize: 14 }}>
          <input type="checkbox" checked={accept} onChange={e => setAccept(e.target.checked)} style={{ width: 20, height: 20, flex: 'none', margin: 0 }} />
          <span>Acepto que Milo cobre su parte {agent ? 'de cada cierre' : 'de cada desembolso'} según este plan{premium ? `, y el cargo diario de ${pro.name} una vez aprobada mi solicitud` : ''}.</span>
        </label>
        {err && <p className="err" role="alert">{err}</p>}
        <div style={{ display: 'flex', gap: 8 }}>
          <button className="btn soft" onClick={() => setOpen(false)}>Cancelar</button>
          <button className="btn" style={{ flex: 1 }} disabled={!accept || busy} onClick={submit}>{busy ? 'Enviando…' : 'Enviar solicitud'}</button>
        </div>
      </>}
    </div>
  );
}
