"use client";

import { useState } from "react";
import { Logo } from "./Logo";

/** Last four digits derived from the user id, so each demo user sees a stable card. Not a real card number. */
export const last4 = (id: string) => String(parseInt(id.replace(/[^0-9a-f]/gi, "").slice(-6) || "0", 16) % 10000).padStart(4, "0");

/**
 * Concept debit card. "VISA" is plain text, not the network's logo: the card does not exist
 * until an issuing bank and a card program are signed. Tap to flip.
 */
export function VisaCard({ name, id, frozen = false }: { name: string; id: string; frozen?: boolean }) {
  const [back, setBack] = useState(false);
  return (
    <div className="vcard-wrap">
      <button type="button" className={`vcard${back ? " back" : ""}`} onClick={() => setBack(!back)}
        aria-label={back ? "Tarjeta, reverso. Toque para ver el frente" : "Tarjeta de débito Coopropiña, concepto. Toque para ver el reverso"}>
        <div className="vface">
          <span className="wm" aria-hidden><Logo size={240} /></span>
          <div className="vf-top"><span>Coopropiña<small>Débito</small></span><span className="concept">CONCEPTO</span></div>
          <span className="vchip" aria-hidden />
          <svg className="nfc" viewBox="0 0 24 30" fill="none" stroke="#fff" strokeWidth="2" strokeLinecap="round" aria-hidden>
            <path d="M6 9c3 3 3 9 0 12M11 6c5 5 5 13 0 18M16 3c7 7 7 17 0 24" /></svg>
          <span className="vnum">•••• •••• •••• {last4(id)}</span>
          <span className="vname"><small>TITULAR</small>{name.toUpperCase()}</span>
          <span className="vbrand">VISA<small>DEBIT</small></span>
          {frozen && <span className="frost">❄ Congelada</span>}
        </div>
        <div className="vface b">
          <span className="stripe" />
          <span className="sig">{name}</span>
          <span className="cvv">•••</span>
          <span className="vlegal">Concepto de diseño, no es una tarjeta real. La emisión requiere un banco emisor aliado y la aprobación del programa de la red de tarjetas.</span>
        </div>
      </button>
    </div>
  );
}
