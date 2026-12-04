// Processor callbacks. Every result is verified before money is credited:
//   azul         browser returns to ApprovedUrl/DeclinedUrl with fields + AuthHash (HMAC check)
//   cardnet      browser returns with SESSION; we ask CardNET for the result server-to-server
//   binance_pay  server webhook signed with Binance's RSA key
// confirm_payment() is idempotent, so retries never double-credit.
import { admin, env, hmacSha512Hex, json, rsaSha256Verify, timingSafeEqual, utf16le } from "../_shared/payments.ts";

const backToApp = (status: string) => Response.redirect(`milo://billetera?pago=${status}`, 302);

Deno.serve(async (req) => {
  const url = new URL(req.url);
  const provider = url.searchParams.get("provider");
  const db = admin();

  if (provider === "azul") {
    const p = Object.fromEntries(url.searchParams);
    const authKey = env("AZUL_AUTH_KEY");
    const fields = ["OrderNumber", "Amount", "AuthorizationCode", "DateTime", "ResponseCode", "IsoCode",
      "ResponseMessage", "ErrorDescription", "RRN"].map((k) => p[k] ?? "").join("");
    const expected = await hmacSha512Hex(utf16le(authKey), utf16le(fields + authKey));
    if (!p.AuthHash || !timingSafeEqual(expected.toLowerCase(), p.AuthHash.toLowerCase())) return backToApp("error");
    const paid = p.IsoCode === "00";
    const { data } = await db.rpc("confirm_payment", {
      p_provider: "azul", p_provider_ref: p.OrderNumber, p_paid: paid,
      p_charged: Number(p.Amount) / 100, p_currency: "DOP", p_event: { ...p, reason: p.ResponseMessage },
    });
    return backToApp(data === "paid" || data === "already_paid" ? "ok" : "rechazado");
  }

  if (provider === "cardnet") {
    const session = url.searchParams.get("session") ?? url.searchParams.get("SESSION");
    if (!session) return backToApp("error");
    const { data: pi } = await db.from("payment_intents").select("last_event").eq("provider", "cardnet").eq("provider_ref", session).single();
    const sk = pi?.last_event?.cardnet_sk;
    if (!sk) return backToApp("error");
    const r = await (await fetch(`${env("CARDNET_BASE_URL")}/sessions/${encodeURIComponent(session)}?sk=${encodeURIComponent(sk)}`)).json();
    const { data } = await db.rpc("confirm_payment", {
      p_provider: "cardnet", p_provider_ref: session, p_paid: r.ResponseCode === "00",
      p_charged: Number(r.Amount ?? 0) / 100, p_currency: "DOP", p_event: { ...r, reason: r.ResponseMessage },
    });
    return backToApp(data === "paid" || data === "already_paid" ? "ok" : "rechazado");
  }

  if (provider === "binance_pay" && req.method === "POST") {
    const body = await req.text();
    const ts = req.headers.get("BinancePay-Timestamp") ?? "", nonce = req.headers.get("BinancePay-Nonce") ?? "";
    const sig = req.headers.get("BinancePay-Signature") ?? "";
    const ok = await rsaSha256Verify(env("BINANCE_PAY_PUBLIC_KEY"), `${ts}\n${nonce}\n${body}\n`, sig).catch(() => false);
    if (!ok) return json({ returnCode: "FAIL", returnMessage: "bad_signature" }, 401);
    const evt = JSON.parse(body);
    if (evt.bizType === "PAY") {
      const d = typeof evt.data === "string" ? JSON.parse(evt.data) : evt.data;
      await db.rpc("confirm_payment", {
        p_provider: "binance_pay", p_provider_ref: d.merchantTradeNo, p_paid: evt.bizStatus === "PAY_SUCCESS",
        p_charged: Number(d.totalFee ?? d.orderAmount), p_currency: d.currency, p_event: evt,
      });
    }
    return json({ returnCode: "SUCCESS", returnMessage: null });
  }

  return json({ error: "unknown_provider" }, 400);
});
