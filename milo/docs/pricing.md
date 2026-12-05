# Milo pricing: market study (5 Dec 2026)

What Milo charges agents and lenders, and why. The numbers live in the database
(`commission_rules`, `partner_fee_plans`, `products`) and were set by migration
`20261205120200_list_now_promotions_prices.sql`.

## What the market charges

| Topic | What we found | Source |
|---|---|---|
| Sale commission in the DR | Usually 3–5% of the price, most often 5%, paid by the seller; no legal cap. | [inmobiliario.do](https://inmobiliario.do/ley-facultaria-mercado-inmobiliario-a-determinar-monto-comision-por-venta-inmuebles/), [FC Abogados](https://fc-abogados.com/en/comision-por-venta-inmobiliaria/) |
| Local portals | Corotos lists for free with paid plans for professionals; SuperCasas and ApartamentosRD also run free listings plus featured plans. Prices are not published. | [Corotos](https://www.corotos.com.do/blog/te-escuchamos-ahora-publicar-en-corotos-es-gratis-e-ilimitado-y-bajamos-los-precios-de-los-planes), [CDN](https://cdn.com.do/estilos-de-vida/planes-corotos-las-nuevas-soluciones-de-ventas-para-profesionales/), [Portal Inmobiliario RD](https://portalinmobiliariord.com/comparar/supercasa-vs-apartamentosrd/) |
| US referral marketplaces | Zillow's pay-at-close (Flex/Preferred) takes about 15–40% of the agent's commission; Premier Agent ads run about US$300 to over US$1,000 a month. | [Zillow](https://www.zillow.com/agents/understand-zillow-premier-agent-costs), [HousingWire](https://www.housingwire.com/articles/zillow-premier-agent-cost/) |
| Mortgage closing fees in the DR | Lenders charge an admin fee (e.g. RD$5,500 at Asociación Popular) plus legal fees of about 0.19–0.41% of the loan; all-in closing costs are about 3–5% of the property value. | [Rexi](https://www.rexi.do/prestamos-hipotecarios/resultados/22762), [Bolsillo Práctico](https://bolsillopractico.com/tu-dinero/prestamos-hipotecarios-rd/) |
| Mortgage leads | LendingTree about US$30–100 per lead, Bankrate about US$100–250; a funded loan costs lenders thousands of dollars in marketing. | [leadPops](https://leadpops.com/blog/bankrate-vs-lendingtree-mortgage-leads) |
| Discounts for new listings | Airbnb's new-listing promotion: 20% off the first bookings; also weekly, monthly, early-bird and last-minute discounts. | [Airbnb](https://www.airbnb.com/e/new-listing-promotion), [Airbnb Help](https://www.airbnb.com/help/article/3421) |

## Milo's prices

**Agents** (out of the 5% commission, only when a deal closes):

| Scenario | Milo | Agent(s) | Share of the commission |
|---|---|---|---|
| Agent brings the deal | 1% | 4% | Milo 20% |
| Co-brokered | 1% | 2% + 2% | Milo 20% |
| Milo refers the buyer | 1.5% | 3.5% | Milo 30% |

Before: 1.5% and 2%. Now at the low end of US referral fees, so a Dominican agent keeps 4 of every 5
points, and still pays nothing up front, which matters next to free local portals.

**Lenders** (only when a loan to a Milo customer is disbursed), the lender picks one:

- 0.5% of the amount lent, minimum US$100 (US$80,000 loan → US$400). Before: 1%, minimum US$150.
- 30% of the closing fees the lender charges, minimum US$100 (US$1,500 in fees → US$450). Before: 25%.

Dominican lender fees are modest, so 1% of the loan would eat most of a lender's margin; 0.5% sits well
below the cost of buying a funded loan through lead sites.

**Premium**, billed daily from the wallet, on top of the per-deal fee, paused any time:

| Plan | Per day | About a month | Before |
|---|---|---|---|
| Agente Pro | US$1.00 | US$30 | US$1.50 |
| Prestamista Pro | US$1.50 | US$45 | US$2.00 |

A tenth of what Premier Agent costs in the US, priced against local portals' featured plans.

**Owners** do not change: free to publish, live at once; 2.5% of a sale (the buyer pays the other
2.5%), one month's rent for long-term rentals, 3% of each short-stay booking, 5% for a business.

## To check with real numbers

These are starting prices from public data. Revisit them after the first 20 closings, and ask a
handful of Santo Domingo agents and two or three lenders whether they would pay them.
