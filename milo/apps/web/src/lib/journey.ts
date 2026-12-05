// What happens after an owner publishes: the steps, the papers Milo asks for, and the money.
import { money } from './format';
import type { MyListing } from './types';

export type Track = 'sale' | 'rent' | 'short' | 'business';
export const trackOf = (l: MyListing): Track =>
  l.kind === 'business_sale' ? 'business' : l.kind === 'short_term_rent' ? 'short'
    : l.kind === 'long_term_rent' || l.kind === 'commercial_rent' ? 'rent' : 'sale';

export interface Doc { type: string; name: string; why: string; optional?: boolean }

export function docsFor(l: MyListing): Doc[] {
  const t = trackOf(l), leased = l.attributes.real_estate === 'leased';
  const d: Doc[] = {
    sale: [
      { type: 'certificado_titulo', name: 'Certificado de título', why: 'Con él pedimos la certificación de estado jurídico al Registro de Títulos.' },
      { type: 'cedula', name: 'Cédula del propietario', why: 'Confirma que quien vende es el titular.' },
      { type: 'ipi', name: 'IPI al día o constancia de exención', why: 'El comprador no hereda deudas de impuesto inmobiliario.' },
      { type: 'plano_catastral', name: 'Plano catastral o deslinde', why: 'Acelera la debida diligencia del comprador.', optional: true },
    ],
    rent: [
      { type: 'cedula', name: 'Cédula del propietario', why: 'Confirma quién arrienda.' },
      { type: 'certificado_titulo', name: 'Título o documento que te permite arrendar', why: 'Prueba tu derecho a alquilar.' },
    ],
    short: [
      { type: 'cedula', name: 'Cédula del anfitrión', why: 'Los huéspedes reservan con anfitriones verificados.' },
      { type: 'certificado_titulo', name: 'Título o autorización del propietario', why: 'Prueba tu derecho a alquilar por noches.' },
      { type: 'permiso_condominio', name: 'Permiso del condominio', why: 'Algunos condominios prohíben estadías cortas.', optional: true },
    ],
    business: [
      { type: 'estados_financieros', name: 'Estados financieros de 3 años', why: 'Base del estado de resultados que ven los compradores con NDA.' },
      { type: 'ir2', name: 'Declaraciones IR-2 (3 años)', why: 'Cotejamos tus cifras con lo declarado a la DGII.' },
      { type: 'rnc', name: 'RNC y registro mercantil', why: 'Confirma que la empresa existe y quién la representa.' },
      { type: 'tss', name: 'Nómina TSS de los últimos 12 meses', why: 'Confirma empleados y cargas laborales.' },
      ...(leased ? [{ type: 'contrato_local', name: 'Contrato de alquiler del local', why: 'El comprador necesita saber cuántos años quedan.' }] : []),
    ],
  }[t];
  if (l.capacity === 'authorized_agent') d.push({ type: 'contrato_corretaje', name: 'Contrato de corretaje con el propietario', why: 'Prueba que el dueño te autorizó por escrito.' });
  if (l.capacity === 'attorney_in_fact') d.push({ type: 'poder', name: 'Poder notarial vigente', why: 'Prueba que actúas en nombre del propietario.' });
  return d;
}

export interface Step { title: string; detail: string; when?: string; done: boolean; tone?: 'warn' }

export function stepsFor(l: MyListing): Step[] {
  const t = trackOf(l), docs = docsFor(l), approved = l.review === 'approved';
  const got = (x: string) => l.docs.some(d => d.type === x);
  const required = docs.filter(d => !d.optional), haveAll = required.every(d => got(d.type));
  const fee = feeFor(l);
  const paused = l.review === 'changes_requested';
  const review: Step = paused
    ? { title: 'Pausado: Milo pidió cambios', detail: (l.reviewNotes ? l.reviewNotes + ' ' : '') + 'Corrige y vuelve a enviar; se publica de nuevo al instante.', done: false, tone: 'warn' }
    : { title: 'Revisión del anuncio, en paralelo', detail: 'Tu anuncio ya está en línea mientras miramos fotos, precio, descripción y términos. Si algo no cuadra, lo pausamos y te decimos qué corregir.', when: approved ? undefined : 'Hasta 2 horas', done: approved };
  const docsStep: Step = { title: 'Tus documentos', detail: `${required.filter(d => got(d.type)).length} de ${required.length} subidos. Solo el equipo de Milo los ve.`, done: haveAll };
  const sentAt = l.submittedAt ? new Date(l.submittedAt).toLocaleString('es-DO', { dateStyle: 'medium', timeStyle: 'short' }) : undefined;
  const live: Step = { title: 'Enviado y publicado', detail: t === 'business' ? 'Los compradores ya ven el resumen (precio, ventas, flujo del dueño). Las finanzas completas, solo con NDA firmado.' : 'Visible al instante en la búsqueda y en el mapa, con ubicación aproximada y tus promociones.', when: sentAt, done: l.live };
  const first: Step[] = [live, review, docsStep];
  const rest: Record<typeof t, Step[]> = {
    sale: [
      { title: 'Verificación del título', detail: 'Pedimos la certificación de estado jurídico al Registro de Títulos. Si está limpio, tu anuncio lleva la insignia "Título verificado".', when: '24 a 72 horas', done: l.titleVerified },
      { title: 'Visitas, mensajes y cartas de intención', detail: 'Te avisamos por WhatsApp y aquí. Nadie compra directo: el comprador envía una carta de intención con precio, forma de pago y plazos.', done: false },
      { title: 'Promesa de venta y arras', detail: 'Aceptas una oferta, se firma la promesa y las arras (5 a 20%) quedan en custodia mientras el comprador hace su debida diligencia.', done: false },
      { title: 'Cierre ante notario', detail: `Firma del contrato de compraventa, pago y traspaso en el Registro de Títulos. ${fee}`, done: false },
    ],
    rent: [
      { title: 'Verificación de tu derecho a arrendar', detail: 'Cotejamos el título o el mandato con tu cédula.', when: '24 horas', done: approved && haveAll },
      { title: 'Solicitudes de inquilinos', detail: 'Ves perfil, ingresos declarados y referencias. Puedes pedir la evaluación de inquilino.', done: false },
      { title: 'Contrato y depósito', detail: `Firma del contrato; el depósito queda en custodia. ${fee}`, done: false },
    ],
    short: [
      { title: 'Reservas', detail: 'Los huéspedes reservan y pagan por adelantado; te avisamos al instante.', done: false },
      { title: 'Cobro', detail: `Te pagamos 24 horas después de la llegada del huésped. ${fee}`, done: false },
    ],
    business: [
      { title: 'Cotejo de cifras', detail: 'Comparamos tu estado de resultados con las declaraciones IR-2 y la nómina TSS. Si cuadran, el anuncio lleva "Finanzas cotejadas".', when: '3 a 5 días', done: approved && haveAll && l.docs.every(d => d.status === 'verified') },
      { title: 'NDA y preguntas', detail: 'Cada comprador firma el acuerdo de confidencialidad antes de ver tus números. Sabes quién firmó.', done: false },
      { title: 'Carta de intención y debida diligencia', detail: 'El comprador propone precio, forma de pago y plazo. Si aceptas, revisa libros, contratos y empleados.', done: false },
      { title: 'Cierre', detail: `Contrato de venta de acciones o de activos ante notario, y traspaso. ${fee}`, done: false },
    ],
  };
  return [...first, ...rest[t]];
}

export function feeFor(l: MyListing): string {
  const t = trackOf(l), c = l.currency;
  if (t === 'sale') return `Milo cobra 5% del precio: 2.5% lo paga el comprador y 2.5% tú (${money(l.price * 0.025, c)}). Recibes ${money(l.price * 0.975, c)} antes de impuestos.`;
  if (t === 'business') return `Honorarios de intermediación: 5% (${money(l.price * 0.05, c)}). Recibes ${money(l.price * 0.95, c)} antes de impuestos.`;
  if (t === 'rent') return `Honorarios: un mes de renta (${money(l.price, c)}), una sola vez al firmar.`;
  return `Comisión de servicio: 3% de cada reserva (${money(l.price * 0.03, c)} por noche).`;
}
