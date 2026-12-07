import type { Data } from "@/lib/store";
import type { Company, Profile } from "@/lib/types";

export type NavItem = { href: string; label: string; icon: string };

const I = {
  home: "M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z",
  plus: "M12 4v16M4 12h16",
  chart: "M4 20V10M10 20V4M16 20v-7M22 20H2",
  sprout: "M12 21v-8M12 13c0-4 3-7 8-7 0 5-3 8-8 7zM12 13c0-3-2-6-7-6 0 4 2 6 7 6z",
  user: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21a8 8 0 0 1 16 0",
  doc: "M7 3h7l5 5v13H7zM14 3v5h5",
  cash: "M3 7h18v10H3zM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z",
  gear: "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM19 12l2-1-1-3-2 .2-1.5-1.5L16.7 5 14 4l-1 2h-2l-1-2-3 1 .2 2L5.7 8.5 4 8.3 3 11l2 1v0l-2 1 1 3 2-.2 1.5 1.5-.2 2 3 1 1-2h2l1 2 3-1-.2-2 1.5-1.5 2 .2 1-3z",
  check: "M4 12l5 5L20 6",
  inbox: "M3 13h5l2 3h4l2-3h5M5 5h14l2 8v6H3v-6z",
  users: "M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM2 21a7 7 0 0 1 14 0M17 4a4 4 0 0 1 0 7M22 21a7 7 0 0 0-4-6",
  list: "M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01",
  card: "M3 6h18v12H3zM3 10h18M7 15h4",
  bank: "M3 10l9-6 9 6M5 10v8M10 10v8M14 10v8M19 10v8M3 21h18",
};

export function navFor(me: Profile, companies: Company[]): NavItem[] {
  const any = (m: keyof Company["mods"]) => companies.some((c) => c.mods[m]);
  if (me.role === "inv") {
    return [
      { href: "/app", label: "Inicio", icon: I.home },
      ...(any("invest") ? [{ href: "/app/invertir", label: "Invertir", icon: I.plus }] : []),
      { href: "/app/tarjeta", label: "Tarjeta", icon: I.card },
      ...(any("cycles") ? [{ href: "/app/ciclos", label: "Ciclos", icon: I.chart }] : []),
      ...(any("projects") ? [{ href: "/app/proyectos", label: "Proyectos", icon: I.sprout }] : []),
      { href: "/app/perfil", label: "Perfil", icon: I.user },
    ];
  }
  if (me.role === "prod") {
    return [
      { href: "/app", label: "Inicio", icon: I.home },
      { href: "/app/solicitudes", label: "Solicitudes", icon: I.inbox },
      { href: "/app/ciclos", label: "Ciclos", icon: I.chart },
      { href: "/app/perfil", label: "Perfil", icon: I.user },
    ];
  }
  if (me.role === "bank") {
    return [
      { href: "/app", label: "Custodia", icon: I.bank },
      { href: "/app/solicitudes", label: "Financiamientos", icon: I.inbox },
      { href: "/app/pagos", label: "Pagos", icon: I.cash },
      { href: "/app/actividad", label: "Actividad", icon: I.list },
    ];
  }
  if (me.role === "coop") {
    const co = companies.find((c) => c.id === me.company_id);
    const on = (m: keyof Company["mods"]) => !!co?.mods[m];
    return [
      { href: "/app", label: "Cooperativa", icon: I.home },
      { href: "/app/solicitudes", label: "Solicitudes", icon: I.inbox },
      { href: "/app/productores", label: "Productores", icon: I.users },
      ...(on("projects") ? [{ href: "/app/proyectos", label: "Proyectos", icon: I.sprout }] : []),
      ...(on("permits") ? [{ href: "/app/permisos", label: "Permisos", icon: I.doc }] : []),
      ...(on("cycles") ? [{ href: "/app/ciclos", label: "Ciclos", icon: I.chart }] : []),
      { href: "/app/perfil", label: "Perfil", icon: I.user },
    ];
  }
  return [
    { href: "/app", label: "Decisiones", icon: I.check },
    { href: "/app/solicitudes", label: "Solicitudes", icon: I.inbox },
    { href: "/app/pagos", label: "Pagos", icon: I.cash },
    { href: "/app/usuarios", label: "Usuarios", icon: I.users },
    { href: "/app/permisos", label: "Permisos", icon: I.doc },
    { href: "/app/ciclos", label: "Ciclos", icon: I.chart },
    { href: "/app/actividad", label: "Actividad", icon: I.list },
    { href: "/app/config", label: "Empresas", icon: I.gear },
  ];
}

/** Items waiting on the signed-in user, per page: shown as badges in the navigation. */
export function todoCounts(d: Data): Record<string, number> {
  const me = d.me, c: Record<string, number> = {};
  const add = (k: string, n: number) => { if (n > 0) c[k] = (c[k] ?? 0) + n; };
  const mine = (r: Data["requests"][number]) => r.requester === me.id;
  if (me.role === "inv") add("/app", d.certs.filter((x) => x.owner === me.id && x.status === "pending_payment").length);
  if (me.role === "prod" || me.role === "coop") add("/app/solicitudes", d.requests.filter((r) => mine(r) && r.status === "changes").length);
  if (me.role === "prod") add("/app", d.cycles.filter((y) => y.status === "returned" && d.farms.some((f) => f.id === y.farm_id && f.producer_id === me.id)).length);
  if (me.role === "coop") add("/app", d.cycles.filter((y) => y.status === "verified" && !y.distributed && d.farms.some((f) => f.id === y.farm_id && f.company_id === me.company_id)).length);
  if (me.role === "bank" || me.role === "admin") add("/app", d.certs.filter((x) => x.status === "payment_sent").length);
  if (me.role === "bank") {
    add("/app/solicitudes", d.requests.filter((r) => r.kind === "financing" && (r.status === "pre_approved" || r.status === "approved")).length);
    add("/app/pagos", d.payouts.filter((p) => p.status === "pending" && p.pay_month <= new Date().toISOString().slice(0, 10)).length);
  }
  if (me.role === "admin") {
    add("/app", d.cycles.filter((y) => y.status === "reported").length);
    add("/app/solicitudes", d.requests.filter((r) => r.status === "submitted" || (r.status === "pre_approved" && r.kind !== "financing")).length);
    add("/app/usuarios", d.people.filter((p) => p.kyc_status === "pending").length);
  }
  return c;
}
