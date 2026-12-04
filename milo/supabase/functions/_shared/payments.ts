// Shared helpers for the payment edge functions (Deno).
// Field names and signing rules follow each processor's merchant integration guide;
// check them against the guide each processor sends with the merchant account before going live.
import { createClient } from "npm:@supabase/supabase-js@2";

export const env = (k: string) => {
  const v = Deno.env.get(k);
  if (!v) throw new Error(`missing_env_${k}`);
  return v;
};

export const admin = () => createClient(env("SUPABASE_URL"), env("SUPABASE_SERVICE_ROLE_KEY"), {
  auth: { persistSession: false },
});

const enc = new TextEncoder();
const hex = (b: ArrayBuffer) => [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, "0")).join("");

export async function hmacSha512Hex(key: Uint8Array, data: Uint8Array) {
  const k = await crypto.subtle.importKey("raw", key, { name: "HMAC", hash: "SHA-512" }, false, ["sign"]);
  return hex(await crypto.subtle.sign("HMAC", k, data));
}

// Azul hashes the UTF-16LE bytes of the concatenated fields.
export const utf16le = (s: string) => {
  const out = new Uint8Array(s.length * 2);
  for (let i = 0; i < s.length; i++) { const c = s.charCodeAt(i); out[i * 2] = c & 0xff; out[i * 2 + 1] = c >> 8; }
  return out;
};
export const utf8 = (s: string) => enc.encode(s);

export function timingSafeEqual(a: string, b: string) {
  if (a.length !== b.length) return false;
  let r = 0;
  for (let i = 0; i < a.length; i++) r |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return r === 0;
}

export async function rsaSha256Verify(pemPublicKey: string, data: string, signatureB64: string) {
  const der = Uint8Array.from(atob(pemPublicKey.replace(/-----[^-]+-----|\s/g, "")), (c) => c.charCodeAt(0));
  const key = await crypto.subtle.importKey("spki", der, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
  const sig = Uint8Array.from(atob(signatureB64), (c) => c.charCodeAt(0));
  return crypto.subtle.verify("RSASSA-PKCS1-v1_5", key, sig, enc.encode(data));
}

// Short numeric order number for Azul (it limits OrderNumber length), derived from the intent id.
export const azulOrderNumber = (intentId: string) =>
  (BigInt("0x" + intentId.replace(/-/g, "").slice(0, 12)) % 10n ** 15n).toString();

export const tradeNo = (intentId: string) => intentId.replace(/-/g, "");   // 32 alphanumerics

export const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
