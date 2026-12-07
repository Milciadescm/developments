// Small confirmations at the bottom of the screen ("Guardado · Ver"), as in Airbnb and iOS.
export interface Toast { id: number; text: string; href?: string; action?: string }
const subs = new Set<(t: Toast) => void>();
let n = 0;
export function toast(text: string, link?: { href: string; label: string }) {
  const t = { id: ++n, text, href: link?.href, action: link?.label };
  subs.forEach(f => f(t));
}
export function onToast(f: (t: Toast) => void) { subs.add(f); return () => { subs.delete(f); }; }
