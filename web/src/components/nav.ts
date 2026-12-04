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
};

export function navFor(me: Profile, companies: Company[]): NavItem[] {
  const any = (m: keyof Company["mods"]) => companies.some((c) => c.mods[m]);
  if (me.role === "inv") {
    return [
      { href: "/app", label: "Inicio", icon: I.home },
      ...(any("invest") ? [{ href: "/app/invertir", label: "Invertir", icon: I.plus }] : []),
      ...(any("cycles") ? [{ href: "/app/ciclos", label: "Ciclos", icon: I.chart }] : []),
      ...(any("projects") ? [{ href: "/app/proyectos", label: "Proyectos", icon: I.sprout }] : []),
      { href: "/app/perfil", label: "Perfil", icon: I.user },
    ];
  }
  if (me.role === "coop") {
    const co = companies.find((c) => c.id === me.company_id);
    const on = (m: keyof Company["mods"]) => !!co?.mods[m];
    return [
      { href: "/app", label: "Cooperativa", icon: I.home },
      ...(on("projects") ? [{ href: "/app/proyectos", label: "Proyectos", icon: I.sprout }] : []),
      ...(on("permits") ? [{ href: "/app/permisos", label: "Permisos", icon: I.doc }] : []),
      ...(on("cycles") ? [{ href: "/app/ciclos", label: "Ciclos", icon: I.chart }] : []),
      { href: "/app/perfil", label: "Perfil", icon: I.user },
    ];
  }
  return [
    { href: "/app", label: "Decisiones", icon: I.check },
    { href: "/app/pagos", label: "Pagos", icon: I.cash },
    { href: "/app/permisos", label: "Permisos", icon: I.doc },
    { href: "/app/ciclos", label: "Ciclos", icon: I.chart },
    { href: "/app/config", label: "Empresas", icon: I.gear },
  ];
}
