import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "fig"
RAW = ROOT / "data_raw"
d = pd.read_csv(RAW / "base_con_predicciones.csv", parse_dates=["indice_tiempo"]).set_index("indice_tiempo")

AZUL, NARANJA, AQUA, GRIS, VIOLETA = "#257de0", "#f47230", "#00b894", "#7a7a7a", "#8b5cf6"
TXT = "#333333"
plt.rcParams.update({
    "font.size": 13, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#9a9a9a", "axes.labelcolor": TXT, "xtick.color": TXT, "ytick.color": TXT,
    "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.8, "legend.frameon": False,
})
FUENTE = "Fuente: elaboración propia con datos de INDEC y BCRA (datos.gob.ar)."
covid = d.q.isin(["2020Q2", "2020Q3"])

# Figura 1: cuánto vale hoy, en términos reales, $100 ahorrados a principios de 2017
idx = pd.DataFrame(index=[pd.Timestamp("2017-01-01")] + list(d.index))
for col, s in [("pesos", d.r_pesos), ("colchon", d.r_colchon), ("deposito", d.r_deposito), ("consumo", d.dc)]:
    idx[col] = 100 * np.exp(np.r_[0, s.cumsum().values])

fig, ax = plt.subplots(figsize=(10, 5.6))
ax.plot(idx.index, idx.pesos, color=AZUL, lw=2.2, label="Plazo fijo en pesos")
ax.plot(idx.index, idx.colchon, color=NARANJA, lw=2.2, label="Dólares en el colchón")
ax.plot(idx.index, idx.deposito, color=AQUA, lw=2.2, ls=(0, (5, 2)), label="Dólares en plazo fijo")
ax.plot(idx.index, idx.consumo, color=GRIS, lw=2, ls=":", label="Consumo privado")
ax.axhline(100, color="#9a9a9a", lw=0.8)
for col in ["pesos", "colchon", "deposito", "consumo"]:
    ax.annotate(f"{idx[col].iloc[-1]:.0f}", (idx.index[-1], idx[col].iloc[-1]), xytext=(6, 0),
                textcoords="offset points", va="center", fontsize=12, color=TXT)
ax.set_ylabel("Índice real, 1er trim. 2017 = 100")
ax.set_title("Valor real de $100 ahorrados a principios de 2017", loc="left", fontsize=15, color=TXT)
ax.legend(loc="lower left", fontsize=11.5)
ax.set_xlim(idx.index[0], idx.index[-1] + pd.Timedelta(days=200))
fig.text(0.01, 0.01, FUENTE + " Retornos reales ex post, deflactados por IPC.", fontsize=9, color="#666666")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(FIG / "fig1_motivacion.png", dpi=200)
plt.close(fig)

# Figura 2: crecimiento del consumo contra cada retorno real
m = d[~covid]
fig, axes = plt.subplots(1, 2, figsize=(10, 5), sharey=True)
for ax, col, c, titulo in [(axes[0], "r_pesos", AZUL, "Tasa real en pesos"), (axes[1], "r_colchon", NARANJA, "Retorno real del dólar")]:
    ax.scatter(100 * m[col], 100 * m.dc, s=55, color=c, edgecolor="white", linewidth=1.2, zorder=3)
    b, a = np.polyfit(m[col], m.dc, 1)
    xs = np.linspace(m[col].min(), m[col].max(), 50)
    ax.plot(100 * xs, 100 * (a + b * xs), color=TXT, lw=1.6)
    ax.set_title(f"{titulo}\npendiente {b:.2f}".replace(".", ","), loc="left", fontsize=13.5, color=TXT)
    ax.set_xlabel("Retorno real del trimestre (%)")
    ax.axhline(0, color="#9a9a9a", lw=0.8)
    ax.axvline(0, color="#9a9a9a", lw=0.8)
for lab in ["2024Q1", "2018Q3", "2024Q2"]:
    r = m[m.q == lab].iloc[0]
    for ax, col in [(axes[0], "r_pesos"), (axes[1], "r_colchon")]:
        ax.annotate(lab.replace("Q", "T"), (100 * r[col], 100 * r.dc), xytext=(5, -12), textcoords="offset points", fontsize=10, color="#555555")
axes[0].set_ylabel("Crecimiento del consumo privado (%)")
fig.text(0.01, 0.01, FUENTE + " 2017T2-2026T2 sin 2020T2-T3, 35 trimestres.", fontsize=9, color="#666666")
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(FIG / "fig2_dispersion.png", dpi=200)
plt.close(fig)

# Figura 3: consumo observado contra el que predice el modelo calibrado
fig, ax = plt.subplots(figsize=(10, 5.2))
ax.axvspan(pd.Timestamp("2020-03-01"), pd.Timestamp("2020-08-31"), color="#f0f0f0", zorder=0)
ax.plot(d.index, 100 * d.dc.where(~covid), color=GRIS, lw=2.2, marker="o", ms=4, label="Observado")
ax.plot(d.index, 100 * d.pred_base, color=NARANJA, lw=2, label="Modelo, 13% depositantes")
ax.plot(d.index, 100 * d.pred_todos_D, color=AZUL, lw=2, ls=(0, (5, 2)), label="Modelo, todos miran la tasa en pesos")
ax.axhline(0, color="#9a9a9a", lw=0.8)
ax.set_ylabel("Crecimiento trimestral del consumo (%)")
ax.set_title("Consumo observado y predicho por la Euler calibrada (σ = 2)", loc="left", fontsize=15, color=TXT)
ax.legend(loc="lower left", fontsize=11, ncol=1)
ax.text(pd.Timestamp("2020-05-15"), ax.get_ylim()[1] * 0.95, "pandemia\n(fuera)", ha="center", va="top", fontsize=9.5, color="#666666")
fig.text(0.01, 0.01, FUENTE + " Constante calibrada para igualar el crecimiento medio.", fontsize=9, color="#666666")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(FIG / "fig3_predicho.png", dpi=200)
plt.close(fig)

# Figura 4: valor real de $100 ahorrados al inicio de la estabilización (fin de diciembre de 2023)
ix = pd.read_csv(RAW / "indice_real_desde_dic2023.csv", parse_dates=["indice_tiempo"]).set_index("indice_tiempo")
fig, ax = plt.subplots(figsize=(10, 5.6))
series4 = [("pesos", AZUL, "-", "Plazo fijo en pesos"), ("oficial", NARANJA, "-", "Dólar oficial"),
           ("mep", VIOLETA, (0, (5, 2)), "Dólar MEP"), ("blue", GRIS, ":", "Dólar blue")]
for col, c, ls, lab in series4:
    ax.plot(ix.index, ix[col], color=c, lw=2.2, ls=ls, label=lab)
ends = sorted([(ix[col].iloc[-1], col) for col, *_ in series4])
last_y = -1e9
for val, col in ends:
    y = max(val, last_y + 3.2)
    ax.annotate(f"{val:.0f}", (ix.index[-1], y), xytext=(6, 0), textcoords="offset points", va="center", fontsize=12, color=TXT)
    last_y = y
ax.axhline(100, color="#9a9a9a", lw=0.8)
ax.set_ylabel("Índice real, fin de dic. 2023 = 100")
ax.set_title("Valor real de $100 ahorrados al inicio de la estabilización", loc="left", fontsize=15, color=TXT)
ax.legend(loc="lower left", fontsize=11.5)
ax.set_xlim(ix.index[0], ix.index[-1] + pd.Timedelta(days=45))
fig.text(0.01, 0.01, "Fuente: elaboración propia con datos de INDEC y BCRA (datos.gob.ar) y argentinadatos.com (MEP y blue). Datos mensuales, cotizaciones de fin de mes.",
         fontsize=9, color="#666666")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(FIG / "fig4_desde_estabilizacion.png", dpi=200)
plt.close(fig)

# Figura 5: el coeficiente de cada retorno según cómo se mide
t = pd.read_csv(FIG / "tabla_mco.csv")
filas = [("(1) oficial, ex post", "r_colchon", "Oficial, realizado"),
         ("(3) MEP, ex post", "r_colchon_mep", "MEP, realizado"),
         ("(4) blue, ex post", "r_colchon_blue", "Blue, realizado"),
         ("(5) REM, esperado", "e_r_colchon", "Oficial, esperado (REM)"),
         ("(8) desde 2024T1, oficial", "r_colchon", "Oficial, desde 2024"),
         ("(9) desde 2024T1, MEP", "r_colchon_mep", "MEP, desde 2024")]
fig, ax = plt.subplots(figsize=(10, 5.2))
ax.grid(axis="y", visible=False)
for i, (mod, var_d, lab) in enumerate(filas):
    y = len(filas) - 1 - i
    var_p = "e_r_pesos" if "REM" in mod else "r_pesos"
    for var, c, off in [(var_p, AZUL, 0.12), (var_d, NARANJA, -0.12)]:
        r = t[(t.modelo == mod) & (t.variable == var)].iloc[0]
        ax.plot([r.coef - 1.96 * r.se, r.coef + 1.96 * r.se], [y + off, y + off], color=c, lw=2.2)
        ax.scatter(r.coef, y + off, s=70, color=c, edgecolor="white", linewidth=1.2, zorder=3)
ax.axvline(0, color="#9a9a9a", lw=1)
ax.set_yticks(range(len(filas)))
ax.set_yticklabels([f[2] for f in filas][::-1])
ax.scatter([], [], color=AZUL, s=70, label="Tasa real en pesos")
ax.scatter([], [], color=NARANJA, s=70, label="Retorno real del dólar")
ax.legend(loc="lower left", fontsize=11)
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.1f}".replace(".", ",").replace("-", "−")))
ax.set_xlabel("Coeficiente sobre el crecimiento del consumo (con intervalo del 95%)")
ax.set_title("El signo del dólar según cómo se lo mide", loc="left", fontsize=15, color=TXT)
fig.text(0.01, 0.01, "MCO con errores HAC. Muestra completa: 2017T2-2026T2 sin 2020T2-T3. Desde 2024: 10 trimestres.",
         fontsize=9, color="#666666")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(FIG / "fig5_coeficientes.png", dpi=200)
plt.close(fig)

# Figura 6 (Substack): retorno del dólar y consumo, antes y después de la estabilización
fig, axes = plt.subplots(1, 2, figsize=(10, 4.8), sharey=True)
for ax, (a, b, titulo) in zip(axes, [("2017-04-01", "2023-10-01", "2017 a 2023"), ("2024-01-01", "2026-04-01", "Desde 2024")]):
    s = m.loc[a:b]
    ax.scatter(100 * s.r_colchon_mep, 100 * s.dc, s=60, color=NARANJA, edgecolor="white", linewidth=1.2, zorder=3)
    bb, aa = np.polyfit(s.r_colchon_mep, s.dc, 1)
    xs = np.linspace(s.r_colchon_mep.min(), s.r_colchon_mep.max(), 50)
    ax.plot(100 * xs, 100 * (aa + bb * xs), color=TXT, lw=1.6)
    ax.set_title(titulo, loc="left", fontsize=14, color=TXT)
    ax.set_xlabel("Cuánto rindió el dólar MEP en el trimestre,\ndescontada la inflación (%)")
    ax.axhline(0, color="#9a9a9a", lw=0.8)
    ax.axvline(0, color="#9a9a9a", lw=0.8)
axes[0].set_ylabel("Cuánto creció el consumo (%)")
fig.suptitle("Cuando el dólar rendía más, el consumo crecía menos. Desde 2024, ya no", x=0.01, ha="left", fontsize=15, color=TXT)
fig.text(0.01, 0.01, "Cada punto es un trimestre. Fuente: elaboración propia con datos de INDEC, BCRA y argentinadatos.com. Sin 2020T2-T3 (pandemia).",
         fontsize=9, color="#666666")
fig.tight_layout(rect=(0, 0.04, 1, 0.95))
fig.savefig(FIG / "fig6_substack.png", dpi=200)
plt.close(fig)
