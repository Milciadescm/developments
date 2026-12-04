// POST { intent_id } with the user's JWT. The intent was created by the app with
// rpc('create_topup_intent'). Returns how to send the user to the processor:
//   { kind: "form_post", url, fields }   Azul and CardNET hosted payment pages
//   { kind: "redirect", url, deeplink }  Binance Pay checkout (opens the Binance app)
import { admin, azulOrderNumber, env, hmacSha512Hex, json, tradeNo, utf16le } from "../_shared/payments.ts";

Deno.serve(async (req) => {
  if (req.method !== "POST") return json({ error: "method_not_allowed" }, 405);
  const db = admin();
  const jwt = (req.headers.get("authorization") ?? "").replace(/^Bearer /, "");
  const { data: who } = await db.auth.getUser(jwt);
  if (!who?.user) return json({ error: "not_authenticated" }, 401);

  const { intent_id } = await req.json();
  const { data: pi } = await db.from("payment_intents").select("*").eq("id", intent_id).single();
  if (!pi || pi.created_by !== who.user.id || pi.status !== "created") return json({ error: "intent_not_open" }, 404);

  const { data: fxRow } = await db.from("app_settings").select("value").eq("key", "usd_dop_rate").single();
  const usdDop = Number(fxRow?.value ?? 0);
  const base = env("PUBLIC_FUNCTIONS_URL");   // e.g. https://<ref>.supabase.co/functions/v1

  try {
    if (pi.provider === "azul") {
      const dop = Math.round(pi.amount_usd * usdDop * 100) / 100;
      const order = azulOrderNumber(pi.id);
      const back = `${base}/payments-webhook?provider=azul`;
      const f: Record<string, string> = {
        MerchantId: env("AZUL_MERCHANT_ID"), MerchantName: "Milo", MerchantType: "Servicios",
        CurrencyCode: "$", OrderNumber: order, Amount: String(Math.round(dop * 100)), ITBIS: "000",
        ApprovedUrl: back, DeclinedUrl: back, CancelUrl: back,
        UseCustomField1: "0", CustomField1Label: "", CustomField1Value: "",
        UseCustomField2: "0", CustomField2Label: "", CustomField2Value: "",
      };
      const authKey = env("AZUL_AUTH_KEY");
      const order_ = ["MerchantId", "MerchantName", "MerchantType", "CurrencyCode", "OrderNumber", "Amount", "ITBIS",
        "ApprovedUrl", "DeclinedUrl", "CancelUrl", "UseCustomField1", "CustomField1Label", "CustomField1Value",
        "UseCustomField2", "CustomField2Label", "CustomField2Value"];
      f.AuthHash = await hmacSha512Hex(utf16le(authKey), utf16le(order_.map((k) => f[k]).join("") + authKey));
      const url = env("AZUL_PAYMENT_PAGE_URL");
      await db.rpc("attach_checkout", { p_intent: pi.id, p_provider_ref: order, p_checkout_url: url, p_charge_amount: dop, p_fx_rate: usdDop });
      return json({ kind: "form_post", url, fields: f });
    }

    if (pi.provider === "cardnet") {
      const dop = Math.round(pi.amount_usd * usdDop * 100) / 100;
      const api = env("CARDNET_BASE_URL");   // lab or production host from CardNET
      const back = `${base}/payments-webhook?provider=cardnet`;
      const r = await fetch(`${api}/sessions`, {
        method: "POST", headers: { "content-type": "application/json" },
        body: JSON.stringify({
          TransactionType: "200", CurrencyCode: "214", AcquiringInstitutionCode: "349",
          MerchantType: env("CARDNET_MERCHANT_TYPE"), MerchantNumber: env("CARDNET_MERCHANT_NUMBER"),
          MerchantTerminal: env("CARDNET_MERCHANT_TERMINAL"), ReturnUrl: back, CancelUrl: back,
          PageLanguaje: "ESP", OrdenId: tradeNo(pi.id).slice(0, 20), TransactionId: tradeNo(pi.id).slice(0, 6),
          Amount: String(Math.round(dop * 100)).padStart(12, "0"), Tax: "000000000000", MerchantName: "MILO DO",
        }),
      });
      const s = await r.json();
      if (!s.SESSION) throw new Error("cardnet_session_failed");
      await db.rpc("attach_checkout", { p_intent: pi.id, p_provider_ref: s.SESSION, p_checkout_url: `${api}/authorize`, p_charge_amount: dop, p_fx_rate: usdDop });
      await db.from("payment_intents").update({ last_event: { cardnet_sk: s["session-key"] } }).eq("id", pi.id);
      return json({ kind: "form_post", url: `${api}/authorize`, fields: { SESSION: s.SESSION } });
    }

    if (pi.provider === "binance_pay") {
      // Quote in the charge currency (BTC by default) at the current Binance price.
      const cur = pi.charge_currency;
      let perUsd = 1;
      if (cur !== "USDT") {
        const t = await (await fetch(`https://api.binance.com/api/v3/ticker/price?symbol=${cur}USDT`)).json();
        perUsd = 1 / Number(t.price);
      }
      const amount = Number((pi.amount_usd * perUsd).toFixed(cur === "USDT" ? 2 : 8));
      const body = JSON.stringify({
        env: { terminalType: "APP" }, merchantTradeNo: tradeNo(pi.id), orderAmount: amount, currency: cur,
        goods: { goodsType: "02", goodsCategory: "Z000", referenceGoodsId: "milo-wallet", goodsName: "Recarga billetera Milo" },
        returnUrl: "milo://billetera", webhookUrl: `${base}/payments-webhook?provider=binance_pay`,
        orderExpireTime: Date.now() + 30 * 60 * 1000,
      });
      const ts = String(Date.now()), nonce = crypto.randomUUID().replace(/-/g, "");
      const sig = (await hmacSha512Hex(new TextEncoder().encode(env("BINANCE_PAY_SECRET")),
        new TextEncoder().encode(`${ts}\n${nonce}\n${body}\n`))).toUpperCase();
      const r = await fetch("https://bpay.binanceapi.com/binancepay/openapi/v2/order", {
        method: "POST", body, headers: {
          "content-type": "application/json", "BinancePay-Timestamp": ts, "BinancePay-Nonce": nonce,
          "BinancePay-Certificate-SN": env("BINANCE_PAY_API_KEY"), "BinancePay-Signature": sig,
        },
      });
      const o = await r.json();
      if (o.status !== "SUCCESS") throw new Error("binance_order_failed");
      await db.rpc("attach_checkout", { p_intent: pi.id, p_provider_ref: tradeNo(pi.id), p_checkout_url: o.data.checkoutUrl, p_charge_amount: amount, p_fx_rate: perUsd });
      return json({ kind: "redirect", url: o.data.checkoutUrl, deeplink: o.data.deeplink, qr: o.data.qrcodeLink });
    }
  } catch (e) {
    await db.from("payment_intents").update({ status: "failed", failure_reason: String(e) }).eq("id", pi.id);
    return json({ error: "processor_unavailable" }, 502);
  }
  return json({ error: "unknown_provider" }, 400);
});
