"""PDF de resultados para la página del proyecto Cueto & Co. (16 dic 2026). Rendimiento HIPOTÉTICO (backtest).

Lee results/curvas.json (fibfvg/curvas.py) y results/proyeccion_2041.json; dibuja las curvas con matplotlib (SVG) y
imprime el HTML a PDF con Chromium (Playwright).
    python -m fibfvg.pdf_web -> descargas/web/CuetoCo_FibFVG_resultados_backtest.pdf
"""
import io
import json
import os
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mtick  # noqa: E402
import pandas as pd  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AZUL, NARANJA = "#257de0", "#f47230"
TINTA, GRIS, REJILLA = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": REJILLA, "axes.labelcolor": GRIS,
                     "xtick.color": GRIS, "ytick.color": GRIS, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": REJILLA, "grid.linewidth": 0.6, "axes.axisbelow": True,
                     "svg.fonttype": "none", "legend.frameon": False})
USD = mtick.FuncFormatter(lambda v, _: f"${v:,.0f}")


def svg(fig):
    b = io.StringIO(); fig.savefig(b, format="svg", bbox_inches="tight"); plt.close(fig)
    s = b.getvalue(); return s[s.index("<svg"):]


def serie(d):
    s = pd.Series(d); s.index = pd.to_datetime(s.index); return s.sort_index()


def fecha_ax(ax, paso=1):
    ax.xaxis.set_major_locator(mdates.YearLocator(paso)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))


def etiqueta(ax, x, y, txt):
    ax.annotate(txt, (x, y), xytext=(6, 0), textcoords="offset points", va="center", fontsize=8.5, color=TINTA)


def graficos(c, p):
    g = c["gft"]; out = {}
    # 1) cuenta GFT: saldo si no se retirara
    s = serie(g["saldo"])
    fig, ax = plt.subplots(figsize=(7.2, 2.4))
    ax.plot(s.index, s.values, color=AZUL, lw=2)
    ax.axhline(100_000, color=GRIS, lw=0.8, ls=(0, (4, 3)))
    ax.yaxis.set_major_formatter(USD); fecha_ax(ax)
    etiqueta(ax, s.index[-1], s.values[-1], f"${s.values[-1]:,.0f}")
    ax.text(s.index[0], 100_000, " inicio $100,000", va="top", fontsize=8, color=GRIS)
    out["gft_saldo"] = svg(fig)
    # 2) pagos acumulados
    q = serie(g["pagos_acumulados"])
    fig, ax = plt.subplots(figsize=(7.2, 2.0))
    ax.step(q.index, q.values, where="post", color=AZUL, lw=2)
    ax.plot(q.index, q.values, "o", color=AZUL, ms=4, mec="white", mew=1)
    ax.yaxis.set_major_formatter(USD); fecha_ax(ax); ax.set_ylim(0, q.max() * 1.15)
    etiqueta(ax, q.index[-1], q.values[-1], f"${q.values[-1]:,.0f} en {len(q)} pagos")
    out["gft_pagos"] = svg(fig)
    # 3) pips por mercado (paneles separados: nunca se suman pips de mercados distintos)
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.4))
    for ax, (sym, nom) in zip(axs, (("NAS100", "Nasdaq 100"), ("US500", "S&P 500"))):
        v = serie(g["pips"][sym]); ax.plot(v.index, v.values, color=AZUL, lw=2)
        ax.set_title(f"{nom} (pips; 1 pip = 0.1)", fontsize=9, color=TINTA, loc="left")
        ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"{x:,.0f}")); fecha_ax(ax, 3 if v.index[0].year < 2020 else 1)
        ax.axhline(0, color=GRIS, lw=0.8)
        etiqueta(ax, v.index[-1], v.values[-1], f"{v.values[-1]:+,.0f}")
    fig.tight_layout(w_pad=3)
    out["gft_pips"] = svg(fig)
    # 4) cuenta real desde $2,500 (escala logarítmica)
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    for (nom, v), col, lab in zip(c["real"].items(), (AZUL, NARANJA), ("Ultimate", "Prudente")):
        s = serie({k + "-01": x for k, x in v["saldo_mes"].items()})
        ax.plot(s.index, s.values, color=col, lw=2, label=nom)
        etiqueta(ax, s.index[-1], s.values[-1], f"{lab}: ${s.values[-1]:,.0f}")
    ax.set_yscale("log"); ax.yaxis.set_major_formatter(USD); ax.yaxis.set_minor_formatter(mtick.NullFormatter())
    fecha_ax(ax)
    out["real"] = svg(fig)
    # 5) BSL BTC desde 2018
    b = serie(c["bsl_btc"]["pips"])
    fig, ax = plt.subplots(figsize=(7.2, 2.3))
    ax.plot(b.index, b.values, color=AZUL, lw=2); ax.axhline(0, color=GRIS, lw=0.8)
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"{x:,.0f}")); fecha_ax(ax)
    etiqueta(ax, b.index[-1], b.values[-1], f"{b.values[-1]:+,.0f} pips")
    out["bsl"] = svg(fig)
    # 6) proyección 2027-2041 (dos escenarios prudentes)
    fig, ax = plt.subplots(figsize=(7.2, 2.9))
    for k, col, lab in (("Preset anterior (sin F2F)", AZUL, "Cuenta real, bot con crecimiento moderado"),
                        ("Sin crecimiento del bot real", NARANJA, "Cuenta real, solo depósitos de pagos")):
        a = p[k]["anios"]; x = [int(y) for y in a]; y = [a[i]["cuenta_real"] for i in a]
        ax.plot(x, y, color=col, lw=2, marker="o", ms=4, mec="white", mew=1, label=lab)
        etiqueta(ax, x[-1], y[-1], f"${y[-1] / 1e6:,.1f} M")
    ax.set_yscale("log"); ax.yaxis.set_major_formatter(USD); ax.yaxis.set_minor_formatter(mtick.NullFormatter())
    ax.set_xlim(2026.5, 2043.2); ax.legend(loc="upper left", fontsize=8)
    out["proy"] = svg(fig)
    return out


def html(c, p, G):
    g, rl, bs = c["gft"], c["real"], c["bsl_btc"]
    U, P = rl["Ultimate sin BTC en B24 + F2F 1 %"], rl["Prudente + F2F 0.5 %"]
    filas = "".join(f"<tr><td>{y}</td><td>{v['ops']}</td><td>{v['R']:+.1f} R</td><td>{v['pips']['NAS100']:+,}</td>"
                    f"<td>{(format(v['pips']['US500'], '+,') if int(y) >= 2022 else '—')}</td></tr>" for y, v in g["por_anio"].items())
    pa = p["Preset anterior (sin F2F)"]; sc = p["Sin crecimiento del bot real"]
    hitos = "".join(f"<tr><td>{y}</td><td>{sc['anios'][y]['cuentas']}</td><td>${sc['anios'][y]['pagado_acumulado']:,}</td>"
                    f"<td>${sc['anios'][y]['cuenta_real']:,}</td><td>${pa['anios'][y]['cuenta_real']:,}</td></tr>"
                    for y in ("2027", "2028", "2029", "2031", "2036", "2041"))
    aviso = ("<b>Rendimiento hipotético.</b> Todo lo que aparece aquí sale de un backtest: el bot aplicado a precios históricos, "
             "no operaciones reales. Los resultados hipotéticos tienen límites: se calculan después de conocer el pasado, no "
             "incluyen todo el deslizamiento ni las fallas de ejecución, y ningún resultado pasado garantiza resultados futuros. "
             "Las proyecciones son simulaciones con supuestos. El trading con apalancamiento (CFD, índices, cripto) puede hacer "
             "perder todo el capital. Esto no es asesoría financiera ni una oferta de inversión. La primera cuenta en vivo empezó "
             "el 1 de diciembre de 2026; sus resultados se publicarán verificados por un servicio independiente.")
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Cueto &amp; Co. — FibFVG Pro</title>
<style>
@page {{ size: A4; margin: 16mm 15mm 16mm 15mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: 'DejaVu Sans', sans-serif; color: {TINTA}; font-size: 9.5pt; line-height: 1.45; margin: 0; background: #fff; }}
h1 {{ font-size: 20pt; margin: 0 0 2mm; letter-spacing: -0.3px; }}
h2 {{ font-size: 12.5pt; margin: 7mm 0 1.5mm; }}
h3 {{ font-size: 10pt; margin: 4mm 0 1mm; color: {TINTA}; }}
.sub {{ color: {GRIS}; margin: 0 0 4mm; }}
.aviso {{ border: 1.2px solid #dc3c3d; background: #fdf1f1; padding: 3mm 4mm; border-radius: 3px; font-size: 8.6pt; }}
.tiles {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 3mm; margin: 4mm 0; }}
.tile {{ border: 1px solid {REJILLA}; border-radius: 4px; padding: 2.5mm 3mm; }}
.tile .v {{ font-size: 15pt; font-weight: bold; }}
.tile .l {{ color: {GRIS}; font-size: 8pt; }}
.nota {{ color: {GRIS}; font-size: 8.3pt; margin: 1mm 0 0; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8.6pt; margin-top: 2mm; }}
th, td {{ text-align: right; padding: 1.2mm 2mm; border-bottom: 1px solid {REJILLA}; }}
th:first-child, td:first-child {{ text-align: left; }}
th {{ color: {GRIS}; font-weight: normal; }}
.fig svg {{ width: 100%; height: auto; }}
.fig, table, .tiles {{ break-inside: avoid; }}
h2, h3 {{ break-after: avoid; }}
.pag {{ break-before: page; }}
.dos {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6mm; }}
</style></head><body>
<h1>Cueto &amp; Co. — FibFVG Pro</h1>
<p class="sub">Resultados del backtest de los bots, de lo más antiguo a lo más reciente · actualizado el 16 de diciembre de 2026</p>
<div class="aviso">{aviso}</div>

<h2>1. Cuenta de fondeo de $100,000</h2>
<p>Bot Prop24 en S&amp;P 500 y Nasdaq 100 (0.75 % por operación; en el Nasdaq solo el setup diario) más el bot FVG a FVG
(0.2 %), con un tope de riesgo compartido del 1 % y ninguna operación abierta más de 24 horas ni en fin de semana. Reglas de
la firma: caída máxima de 6 % (trailing), pagos del 80 % cada 14 días. Periodo: marzo de 2017 a diciembre de 2026. Hasta
agosto de 2022 solo hay velas de 1 hora del Nasdaq, así que en esos años opera solo el setup diario del Nasdaq (pocas
operaciones); el S&amp;P 500 y el FVG a FVG entran en septiembre de 2022, cuando empiezan las velas de 15 minutos.</p>
<div class="tiles">
<div class="tile"><div class="v">{g['operaciones']}</div><div class="l">operaciones</div></div>
<div class="tile"><div class="v">+{g['R_por_op'] * 100:.0f} pips</div><div class="l">promedio por operación (1R = 100 pips)</div></div>
<div class="tile"><div class="v">{g['peor_caida_pct']:.1f} %</div><div class="l">peor caída (límite de la firma 6 %)</div></div>
<div class="tile"><div class="v">${g['total_pagado']:,}</div><div class="l">{g['pagos']} pagos · cuenta nunca quemada</div></div>
</div>
<h3>Saldo de la cuenta si nunca se retirara</h3><div class="fig">{G['gft_saldo']}</div>
<h3>Pagos recibidos (acumulado)</h3><div class="fig">{G['gft_pagos']}</div>
<p class="nota">Acierta el {g['aciertos_pct']} % de las operaciones: las ganadoras son mucho más grandes que las perdedoras.
Desde noviembre de 2022, con todas las piezas: {g['ops_desde_nov_2022']} operaciones, +{g['R_por_op_desde_nov_2022'] * 100:.0f} pips de 100
por operación y ${g['pagado_desde_nov_2022']:,} en {g['pagos_desde_nov_2022']} pagos. El setup de 4 horas del Nasdaq quedó fuera:
de 2017 a 2022 perdía y habría quemado la cuenta en julio de 2020.</p>

<h3>Pips acumulados por mercado (cada mercado por separado)</h3><div class="fig">{G['gft_pips']}</div>
<table><tr><th>Año</th><th>Operaciones</th><th>Resultado</th><th>Pips Nasdaq 100</th><th>Pips S&amp;P 500</th></tr>{filas}</table>
<p class="nota">2017 empieza en marzo. 2026 llega hasta el 5 de diciembre.</p>

<div style="break-inside: avoid"><h2>2. Cuenta real desde $2,500</h2>
<p>Bot de mezcla (Bot 24 h en índices, BSL en BTC, oro desde $5,000) más FVG a FVG. Dos perfiles: Ultimate (más riesgo,
por debajo de $100,000) y prudente (el que se usa desde $100,000). Periodo: noviembre de 2022 a diciembre de 2026, lotes reales del broker.</p>
<div class="fig">{G['real']}</div>
<table><tr><th>Perfil</th><th>Saldo final</th><th>Al año</th><th>Peor caída</th><th>1.ª mitad al año</th><th>2.ª mitad al año</th></tr>
<tr><td>Ultimate</td><td>${U['final']:,}</td><td>{U['anual_pct']:.0f} %</td><td>{U['caida_pct']:.1f} %</td><td>{U['mitad1_anual_pct']:.0f} %</td><td>{U['mitad2_anual_pct']:.0f} %</td></tr>
<tr><td>Prudente</td><td>${P['final']:,}</td><td>{P['anual_pct']:.0f} %</td><td>{P['caida_pct']:.1f} %</td><td>{P['mitad1_anual_pct']:.0f} %</td><td>{P['mitad2_anual_pct']:.0f} %</td></tr></table>
</div><p class="nota">Escala logarítmica. Cuatro años de mercado alcista en índices; una racha mala puede llevar la caída del perfil Ultimate más allá del 20 %.</p>

<div class="pag"></div>
<h2>3. BSL en BTC desde 2017</h2>
<p>La única pieza con nueve años de velas de 15 minutos (Binance). {bs['operaciones']} operaciones desde septiembre de 2017,
+{bs['R_por_op'] * 100:.0f} pips de 100 por operación en promedio (stop típico de {bs['stop_pips_mediana']} pips de BTC;
1 pip = $1 de precio).</p>
<div class="fig">{G['bsl']}</div>
<table><tr><th>Año</th>{"".join(f"<th>{y}</th>" for y in bs["por_anio"])}</tr>
<tr><td>Pips BTC</td>{"".join(f"<td>{v:+,}</td>" for v in bs["por_anio"].values())}</tr></table>

<h2>4. Plan 2027–2041 (proyección, no resultado)</h2>
<p>Una cuenta de fondeo y $2,500 en la cuenta real. Cada pago de la firma se deposita en la cuenta real, que compra nuevas
cuentas de fondeo hasta tener 10 y recompra las que se pierdan. 1,000 simulaciones con meses del backtest tomados al azar.</p>
<div class="fig">{G['proy']}</div>
<table><tr><th>Fin de año</th><th>Cuentas de fondeo</th><th>Pagos acumulados</th><th>Cuenta real (solo depósitos)</th><th>Cuenta real (bot moderado)</th></tr>{hitos}</table>
<p class="nota">Medianas de las simulaciones. Sin crecimiento del bot, la cuenta real es casi igual a la suma de los pagos recibidos. Primer pago estimado: {sc['primer_pago']['fecha']}. La meta de $500,000 en la cuenta real
llega entre {pa['meta_500k']['mediana'][:7]} y {sc['meta_500k']['mediana'][:7]} según el escenario.</p>

<h2>Datos y método</h2>
<p class="nota">Nasdaq 100: velas de 1 hora del broker desde febrero de 2016. S&amp;P 500, Nasdaq 100 y oro: velas de 15 minutos del
broker desde agosto–septiembre de 2022. BTC: velas de 15 minutos de Binance desde agosto de 2017. Resultados después de spread y swaps. Cada regla se acepta solo si gana en las dos
mitades de los datos, con estadístico t de 2 o más y una caída menor al 5 % en $100,000. Se ampliará en el S&amp;P 500, el oro
y el FVG a FVG cuando haya velas más antiguas.</p>
<div class="aviso" style="margin-top:5mm">{aviso}</div>
</body></html>"""


def main():
    c = json.load(open(os.path.join(REPO, "results/curvas.json")))
    p = json.load(open(os.path.join(REPO, "results/proyeccion_2041.json")))
    G = graficos(c, p)
    os.makedirs(os.path.join(REPO, "descargas/web"), exist_ok=True)
    h = os.path.join(REPO, "descargas/web/CuetoCo_FibFVG_resultados_backtest.html")
    pdf = h.replace(".html", ".pdf")
    open(h, "w").write(html(c, p, G))
    js = (f"const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage();"
          f"await p.goto('file://{h}');await p.pdf({{path:'{pdf}',format:'A4',printBackground:true,"
          f"margin:{{top:'16mm',bottom:'16mm',left:'15mm',right:'15mm'}}}});await b.close();}})();")
    subprocess.run(["node", "-e", js], check=True)
    print(pdf)


if __name__ == "__main__":
    main()
