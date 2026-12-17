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
    # 6) historia nov 2022 - dic 2026: cuenta real con las inyecciones de GFT (80 %), Ultimate siempre
    hb = json.load(open(os.path.join(REPO, "results/retiros_P6.json")))["bola"]
    HU = json.load(open(os.path.join(REPO, "results/inyecciones.json")))["historia"]["Ultimate siempre"]
    MDA = lambda v, _: f"${v / 1e6:,.1f} M" if v >= 1e6 else f"${v / 1e3:,.0f} K"
    fig, ax = plt.subplots(figsize=(7.2, 2.4))
    ev = [e for e in hb["colchon1000 80/20 desde nov 2022 | solo depósitos"]["eventos"] if "real" in e and e["que"].startswith("depósito")]
    x = [pd.Timestamp("2022-11-02")] + [pd.Timestamp(e["fecha"]) for e in ev]; y = [2500] + [e["real"] for e in ev]
    ax.step(x, y, where="post", color=NARANJA, lw=2, label="Solo depósitos (sin bot)")
    etiqueta(ax, x[-1], y[-1], f"${y[-1]:,.0f}")
    xu = [pd.Timestamp("2022-11-02")] + [pd.Timestamp(f"{yy}-12-31") for yy in HU]; yu = [2500] + [v["saldo_fin"] for v in HU.values()]
    ax.plot(xu, yu, color=AZUL, lw=2, marker="o", ms=4, mec="white", mew=1, label="Con el bot Ultimate (fin de cada año)")
    etiqueta(ax, xu[-1], yu[-1], MDA(yu[-1], 0))
    ax.set_yscale("log"); ax.yaxis.set_major_formatter(mtick.FuncFormatter(MDA)); ax.yaxis.set_minor_formatter(mtick.NullFormatter())
    fecha_ax(ax); ax.legend(loc="upper left", fontsize=8)
    out["hist_iny"] = svg(fig)
    # 7) plan 2027-2031 (fibfvg/proyeccion_2031.py): retiros GFT por año, mediana con el rango del 5 % al 95 %
    Q = json.load(open(os.path.join(REPO, "results/proyeccion_2031.json")))["percentiles"]
    yrs = [int(y) for y in Q]
    fig, ax = plt.subplots(figsize=(7.2, 2.2))
    med = [Q[str(y)]["retiros_gft"]["50"] for y in yrs]
    lo = [m - Q[str(y)]["retiros_gft"]["5"] for y, m in zip(yrs, med)]; hi = [Q[str(y)]["retiros_gft"]["95"] - m for y, m in zip(yrs, med)]
    ax.bar(yrs, med, width=0.6, color=AZUL, edgecolor="white", label="Mediana")
    ax.errorbar(yrs, med, yerr=[lo, hi], fmt="none", ecolor=GRIS, elinewidth=1, capsize=4, label="Del peor 5 % al mejor 5 %")
    for xi, yi in zip(yrs, med): ax.annotate(f"${yi:,.0f}", (xi, yi), xytext=(14, 3), textcoords="offset points", ha="left", fontsize=7.5)
    ax.yaxis.set_major_formatter(USD); ax.set_xticks(yrs); ax.legend(loc="upper left", fontsize=8)
    out["p31_gft"] = svg(fig)
    # 8) plan 2027-2031: cuenta real Ultimate siempre (percentiles por año)
    fig, ax = plt.subplots(figsize=(7.2, 2.8))
    for q, col, lw, ls, lab in (("95", AZUL, 1.4, (0, (4, 2)), "mejor 5 %"), ("50", AZUL, 2.4, "-", "mediana"), ("5", NARANJA, 1.8, "-", "peor 5 %")):
        xx = [2026] + yrs; yy = [2500] + [Q[str(y)]["saldo_fin"][q] for y in yrs]
        ax.plot(xx, yy, color=col, lw=lw, ls=ls, marker="o", ms=4, mec="white", mew=0.8, label=lab)
        etiqueta(ax, xx[-1], yy[-1], f"{lab}: {MDA(yy[-1], 0)}")
    ax.set_yscale("log"); ax.yaxis.set_major_formatter(mtick.FuncFormatter(MDA)); ax.yaxis.set_minor_formatter(mtick.NullFormatter())
    ax.set_xlim(2025.7, 2033.3); ax.set_xticks([2026] + yrs); ax.legend(loc="upper left", fontsize=8)
    out["p31_real"] = svg(fig)
    return out


def html(c, p, G):
    g, rl, bs = c["gft"], c["real"], c["bsl_btc"]
    U, P = rl["Ultimate sin BTC en B24 + F2F 1 %"], rl["Prudente + F2F 0.5 %"]
    filas = "".join(f"<tr><td>{y}</td><td>{v['ops']}</td><td>{v['R']:+.1f} R</td><td>{v['pips']['NAS100']:+,}</td>"
                    f"<td>{v['pips']['US500']:+,}</td></tr>" for y, v in g["por_anio"].items())
    pg = g["pagos_lista"]; acum = 0; lp = []
    for f, m in pg: acum += m; lp.append((f, m, acum))
    mitad = (len(lp) + 1) // 2
    pagos_tab = "".join(f"<tr><td>{a[0]}</td><td>${a[1]:,}</td><td>${a[2]:,}</td><td>{b[0] if b else ''}</td><td>{f'${b[1]:,}' if b else ''}</td><td>{f'${b[2]:,}' if b else ''}</td></tr>"
                        for a, b in zip(lp[:mitad], lp[mitad:] + [None]))
    HU = json.load(open(os.path.join(REPO, "results/inyecciones.json")))["historia"]["Ultimate siempre"]
    H0 = {k.split(" | ")[1]: v for k, v in json.load(open(os.path.join(REPO, "results/retiros_P6.json")))["bola"].items() if "desde nov 2022" in k}["solo depósitos"]["anual"]
    M = lambda v: f"${v / 1e6:,.2f} M" if abs(v) >= 1e6 else f"${v:,.0f}"
    hist = "".join(f"<tr><td>{y}</td><td>{a['cuentas']}</td><td>${a['retiros_gft']:,}</td><td>${a['gastos_vida']:,}</td><td>${a['inyeccion_neta']:,}</td>"
                   f"<td>{M(a['saldo_inicio'])}</td><td>{M(a['ganancia_bot'])}</td><td>{M(a['saldo_fin'])}</td><td>${H0[y]['real']:,}</td></tr>"
                   for y, a in HU.items())
    nl = json.load(open(os.path.join(REPO, "results/nas_largo.json")))["presets"]
    p6l, p7l = nl["Sin setup B en Nasdaq desde 2017"], nl["Sin setup B desde 2017"]
    PR = json.load(open(os.path.join(REPO, "results/proyeccion_2031.json"))); Q, RS = PR["percentiles"], PR["resumen"]
    q3 = lambda y, c: (Q[y][c]["5"], Q[y][c]["50"], Q[y][c]["95"])
    gft31 = "".join(f"<tr><td>{y}</td><td>{M(q3(y, 'retiros_gft')[0])}</td><td><b>{M(q3(y, 'retiros_gft')[1])}</b></td><td>{M(q3(y, 'retiros_gft')[2])}</td>"
                    f"<td>{M(Q[y]['gastos_vida']['50'])}</td><td>{M(Q[y]['inyeccion_neta']['50'])}</td><td>{Q[y]['cuentas_fin']['50']:.0f}</td></tr>" for y in Q)
    real31 = "".join(f"<tr><td>{y}</td><td>{M(q3(y, 'saldo_fin')[0])}</td><td><b>{M(q3(y, 'saldo_fin')[1])}</b></td><td>{M(q3(y, 'saldo_fin')[2])}</td>"
                     f"<td>{M(Q[y]['inyeccion_neta']['50'])}</td><td>{M(Q[y]['ganancia_bot']['50'])}</td>"
                     f"<td>{Q[y]['peor_caida_pct']['50']:.0f} % / {Q[y]['peor_caida_pct']['95']:.0f} %</td></tr>" for y in Q)
    RU = json.load(open(os.path.join(REPO, "results/ruina.json")))
    ruina = "".join(f"<tr><td>{n}</td><td>{RU['historia'][k]['anual_pct']:+.0f} %</td><td>{RU['historia'][k]['caida_pct']:.1f} %</td>"
                    f"<td>{RU['res'][k + ' | backtest']['caida_mediana']:.0f} %</td><td>{RU['res'][k + ' | cero']['caida_50_o_mas_pct']:.1f} %</td>"
                    f"<td>{RU['res'][k + ' | cero']['cero_pct']:.0f} %</td></tr>"
                    for k, n in (("Ultimate", "Ultimate (el que se usa)"), ("Ultimate x2", "Ultimate x2 (opcional)"), ("Prudente", "Prudente (referencia)")))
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
tr.hito td {{ font-weight: bold; background: #f3f7fd; }}
.dos {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6mm; }}
</style></head><body>
<h1>Cueto &amp; Co. — FibFVG Pro</h1>
<p class="sub">Resultados del backtest de los bots, de lo más antiguo a lo más reciente, y plan 2027–2031 · actualizado el 16 de diciembre de 2026</p>
<div class="aviso">{aviso}</div>

<h2>1. Cuenta de fondeo de $100,000</h2>
<p>Bot Prop24 en S&amp;P 500 y Nasdaq 100 (0.75 % por operación; en el Nasdaq solo el setup diario) más el bot FVG a FVG
(0.2 %), con un tope de riesgo compartido del 1 % y ninguna operación abierta más de 24 horas ni en fin de semana. Reglas de
la firma: caída máxima de 6 % (trailing), 80 % de la ganancia para nosotros. <b>Regla de retiro:</b> cuando nuestro 80 % llega a
$3,000 (y pasaron 14 días con 5 días rentables) se retira todo menos $1,000, que se queda en la cuenta como colchón.
Periodo: noviembre de 2022 a diciembre de 2026, cuando hay velas de 15 minutos para todas las piezas.</p>
<div class="tiles">
<div class="tile"><div class="v">{g['operaciones']}</div><div class="l">operaciones</div></div>
<div class="tile"><div class="v">+{g['R_por_op'] * 100:.0f} pips</div><div class="l">promedio por operación (1R = 100 pips)</div></div>
<div class="tile"><div class="v">{g['peor_caida_pct']:.1f} %</div><div class="l">peor caída (límite de la firma 6 %)</div></div>
<div class="tile"><div class="v">${g['total_pagado']:,}</div><div class="l">{g['pagos']} pagos · cuenta nunca quemada</div></div>
</div>
<h3>Saldo de la cuenta si nunca se retirara</h3><div class="fig">{G['gft_saldo']}</div>
<h3>Pagos recibidos (acumulado)</h3><div class="fig">{G['gft_pagos']}</div>
<h3>Fecha y monto de cada retiro</h3>
<table><tr><th>Fecha</th><th>Retiro</th><th>Acumulado</th><th>Fecha</th><th>Retiro</th><th>Acumulado</th></tr>{pagos_tab}</table>
<p class="nota">Acierta el {g['aciertos_pct']} % de las operaciones: las ganadoras son mucho más grandes que las perdedoras.
<b>Prueba larga 2017–2026</b> (Nasdaq con velas de 1 hora y S&amp;P 500 aproximado con velas de 4 horas; antes de septiembre de
2022 solo opera el Prop24, porque no hay velas de 15 minutos para el FVG a FVG): este preset habría quemado la cuenta el
{p6l['gft']['quemada']} por el setup de 4 horas del S&amp;P; sin el setup de 4 horas en ningún mercado la cuenta no se quema en
nueve años (caída máxima {p7l['gft']['peor_caida_pct']:.1f} %). Se está confirmando en el Probador de Estrategias de MT5.</p>

<h3>Pips acumulados por mercado (cada mercado por separado)</h3><div class="fig">{G['gft_pips']}</div>
<table><tr><th>Año</th><th>Operaciones</th><th>Resultado</th><th>Pips Nasdaq 100</th><th>Pips S&amp;P 500</th></tr>{filas}</table>
<p class="nota">2022 incluye solo noviembre y diciembre. 2026 llega hasta el 5 de diciembre.</p>

<div style="break-inside: avoid"><h2>2. Cuenta real desde $2,500</h2>
<p>Bot de mezcla (Bot 24 h en índices, BSL en BTC, oro desde $5,000) más FVG a FVG. Se usa siempre el perfil Ultimate (Bot 24 h
4 %, BSL en BTC 4.5 %, FVG a FVG 1 %, con freno: tras 2 pérdidas seguidas arriesga la mitad y bajo el 80 % del máximo una quinta
parte). El perfil prudente se muestra solo como referencia. La cuenta real lleva el riesgo mayor; la cuenta de fondeo mantiene sus controles. Periodo: noviembre de 2022 a diciembre de 2026, lotes reales del broker.</p>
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

<h2>4. Historia: la cuenta real con lo que pagan las cuentas de fondeo (nov 2022 – dic 2026)</h2>
<p>Una cuenta de fondeo y $2,500 en la cuenta real desde noviembre de 2022. Cada retiro se reparte: <b>20 % para gastos de vida
y 80 % se inyecta en la cuenta real</b>. Mientras haya menos de 10 cuentas de fondeo, la cuenta real compra cuentas nuevas ($760)
con el 50–75 % de cada inyección. Cada fila es un año por separado, no un acumulado.</p>
<div class="fig">{G['hist_iny']}</div>
<div style="break-inside: avoid"><table><tr><th>Año</th><th>Cuentas</th><th>Retiros</th><th>Gastos de vida</th><th>Inyección neta</th><th>Saldo inicio</th><th>Ganancia del bot</th><th>Saldo fin (Ultimate)</th><th>Saldo fin (sin bot)</th></tr>{hist}</table>
<p class="nota">2022: solo noviembre y diciembre. Inyección neta = 80 % de los retiros menos las cuentas compradas. 2026 fue un año muy
alcista para el bot (+624 %); no se espera que se repita.</p></div>

<h2>5. Plan 2027–2031 (proyección, no resultado)</h2>
<p>Empieza el 4 de enero de 2027 con una cuenta de fondeo y $2,500 en la cuenta real. Reglas: retiro con colchón de $1,000, 20 % para
gastos de vida, 80 % inyectado en la cuenta real, compra de cuentas hasta 10 y recompra de las que se pierdan; la cuenta real usa
siempre el perfil Ultimate. 1,000 simulaciones con meses del backtest tomados al azar; en cada columna, el peor 5 %, la mediana y el
mejor 5 %.</p>
<h3>Primero: las cuentas de fondeo</h3>
<p>Primer retiro: mediana el <b>{RS['primer_retiro']['50']}</b> (unos ${RS['primer_retiro_monto_mediano']:,}); en el 90 % de los casos entre
el {RS['primer_retiro']['5']} y el {RS['primer_retiro']['95']}. Diez cuentas: mediana el <b>{RS['diez_cuentas']['50']}</b>
({RS['llegan_a_10_pct']:.0f} % de las simulaciones llega a 10). Retiros totales 2027–2031: {M(RS['retiros_gft_2027_2031']['5'])} (peor 5 %),
<b>{M(RS['retiros_gft_2027_2031']['50'])}</b> (mediana), {M(RS['retiros_gft_2027_2031']['95'])} (mejor 5 %); en el
{RS['sin_ningun_retiro_pct']:.1f} % de las simulaciones no hay ningún retiro.</p>
<div class="fig">{G['p31_gft']}</div>
<table><tr><th>Año</th><th>Retiros (peor 5 %)</th><th>Retiros (mediana)</th><th>Retiros (mejor 5 %)</th><th>Gastos de vida (mediana)</th><th>Inyección neta (mediana)</th><th>Cuentas al cierre</th></tr>{gft31}</table>
<p class="nota">Las 10 cuentas operan la misma estrategia: en 1 de cada 20 años se pueden quemar todas a la vez; se recompran desde la
cuenta real.</p>
<h3>Después: la cuenta real (Ultimate siempre)</h3>
<div class="fig">{G['p31_real']}</div>
<table><tr><th>Año</th><th>Saldo fin (peor 5 %)</th><th>Saldo fin (mediana)</th><th>Saldo fin (mejor 5 %)</th><th>Inyección neta (mediana)</th><th>Ganancia del bot (mediana)</th><th>Peor caída del año (mediana / 1 de cada 20)</th></tr>{real31}</table>
<p class="nota">En 2027 pesa más lo que entra de las cuentas de fondeo; desde 2028 el bot gana más que lo que entra. El peor caso de
todos (las cuentas de fondeo nunca pagan) termina 2031 con {M(RS['saldo_real_2031']['0'])}. <b>Límite real:</b> por encima de unos
$5–10 millones el broker, el lote máximo y la liquidez no dejan repetir estos rendimientos; las cifras de decenas de millones no son
alcanzables tal cual y la estrategia se revisará al llegar a esa escala.</p>
<h3>¿Puede la cuenta real llegar a cero?</h3>
<table><tr><th>Perfil</th><th>Al año (backtest)</th><th>Peor caída (backtest)</th><th>Caída típica (36 meses simulados)</th><th>Si el bot no tiene ventaja: caída de 50 % o más</th><th>Llega a $0</th></tr>{ruina}</table>
<p class="nota">1,000 simulaciones operación por operación desde $2,500, sin inyecciones, con lotes reales de 0.01. Ninguna llega a cero
gracias al freno y al lote mínimo (el bot deja de operar antes que forzar una operación). El riesgo real de quedar en cero es
operativo: operar sin stop, un hueco de precio, un error del broker o del bot.</p>

<h2>6. Fondo de inversión con IA (plan 2033; no es una oferta)</h2>
<p><b>El fondo no existe todavía y no se aceptan inversiones.</b> Se lanzará en 2033 solo después de obtener asesoría legal en
Panamá y las licencias de la Superintendencia del Mercado de Valores (SMV), y se presentará con resultados en vivo verificados
desde 2027, nunca con backtests. Estructura prevista: fondo privado (Acuerdo 5-2004 de la SMV) solo para inversionistas
calificados (patrimonio de al menos $1,000,000 para una persona natural) con inversión inicial mínima de $100,000, administrado por
una sociedad con licencia de Administrador de Inversiones.</p>
<table><tr><th>Nivel</th><th>Ticket</th><th>Para quién</th></tr>
<tr><td>Fundador</td><td>$100,000 – $249,999</td><td>Primeros inversionistas; comisión rebajada fija</td></tr>
<tr><td>Estándar</td><td>$250,000 – $999,999</td><td>Inversionista calificado típico</td></tr>
<tr><td>Ancla</td><td>$1,000,000 – $5,000,000</td><td>Pocos cupos; mejores comisiones, reportes mensuales, acceso directo</td></tr></table>
<p class="nota">Ningún inversionista tendría más del 20 % del fondo, y el fondo tendría un tope total (por ejemplo, $50,000,000)
por la capacidad de la estrategia. Más adelante podría existir un fondo registrado con tickets de $1,000 a $10,000 a través de
puestos de bolsa locales (Latinex). Un fondo de ese tamaño operaría futuros (ES/NQ) con un broker institucional. Referencias: los
fondos de gestores nuevos o cuantitativos suelen pedir entre $100,000 y $500,000. Todo sujeto a revisión legal.</p>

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
