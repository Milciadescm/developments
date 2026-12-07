import { track } from './data';
import { toast } from './toast';

/** Share a listing: the phone's share sheet where there is one, otherwise copy the link. */
export async function shareListing(id: string, title: string, href: string) {
  const url = location.origin + href;
  if (navigator.share) {
    try { await navigator.share({ title: title + ' · Milo', url }); track(id, 'share'); } catch { /* closed the sheet */ }
    return;
  }
  try { await navigator.clipboard.writeText(url); track(id, 'share'); toast('Enlace copiado'); }
  catch { toast('No pudimos copiar el enlace'); }
}
