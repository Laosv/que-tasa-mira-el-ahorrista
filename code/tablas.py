import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "fig"
OUT = ROOT / "paper"
OUT.mkdir(exist_ok=True)

t = pd.read_csv(FIG / "tabla_mco.csv")


def num(x, d=3):
    s = f"{x:.{d}f}".replace(".", ",")
    return s.replace("-", "$-$")


def estrellas(p):
    return "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.1 else ""


def tabla(modelos, filas, nombre, titulo, etiqueta, nota):
    cols = "l" + "c" * len(modelos)
    lineas = [r"\begin{table}[htbp]", r"\centering", r"\footnotesize", r"\setlength{\tabcolsep}{3pt}", f"\\caption{{{titulo}}}", f"\\label{{{etiqueta}}}",
              r"\resizebox{\linewidth}{!}{%", f"\\begin{{tabular}}{{{cols}}}", r"\toprule",
              " & " + " & ".join(f"({m.split(')')[0][1:]})" for m in modelos) + r" \\", r"\midrule"]
    for var, etiq in filas:
        coef, se = [], []
        for m in modelos:
            r = t[(t.modelo == m) & (t.variable.isin(var if isinstance(var, list) else [var]))]
            if len(r):
                r = r.iloc[0]
                coef.append(num(r.coef) + estrellas(r.p))
                se.append("(" + num(r.se) + ")")
            else:
                coef.append("")
                se.append("")
        lineas.append(etiq + " & " + " & ".join(coef) + r" \\")
        lineas.append(" & " + " & ".join(se) + r" \\")
    lineas.append(r"\midrule")
    n = [str(int(t[(t.modelo == m) & (t.variable == "N")].coef.iloc[0])) for m in modelos]
    r2 = [num(t[(t.modelo == m) & (t.variable == "R2")].coef.iloc[0], 2) for m in modelos]
    lineas += ["Trimestres & " + " & ".join(n) + r" \\", "$R^2$ & " + " & ".join(r2) + r" \\", r"\bottomrule",
               r"\end{tabular}}", r"\par\medskip", r"\begin{minipage}{0.95\linewidth}\footnotesize " + nota + r"\end{minipage}",
               r"\end{table}"]
    (OUT / nombre).write_text("\n".join(lineas) + "\n", encoding="utf-8")


filas = [
    (["r_pesos", "e_r_pesos"], "Tasa real en pesos"),
    (["r_colchon", "r_colchon_mep", "r_colchon_blue", "e_r_colchon"], "Retorno real del dólar"),
    ("dw", "Salario real"),
    (["vol", "vol_mep"], "Volatilidad"),
    ("const", "Constante"),
]
modelos = [m for m in t.modelo.unique()]
nota = ("Variable dependiente: crecimiento trimestral del consumo privado desestacionalizado (diferencia de logaritmos). "
        "MCO con errores estándar HAC (Newey-West, dos rezagos) entre paréntesis. *** $p<0{,}01$, ** $p<0{,}05$, * $p<0{,}1$. "
        "El retorno del dólar se mide con el tipo de cambio oficial en (1), (2), (5), (6) y (8), con el MEP en (3), (7) y (9) y con el blue en (4). "
        "En (5) y (6) los retornos son los esperados según el REM. La volatilidad es el logaritmo del cociente entre el máximo y el mínimo del tipo de cambio diario en el trimestre (oficial en (6), MEP en (7)). "
        "Muestra completa: 2017T2 a 2026T2 sin 2020T2 y 2020T3; (8) y (9), desde 2024T1.")
tabla(modelos, filas, "tab_regresiones.tex", "Crecimiento del consumo y retornos reales", "tab:regresiones", nota)

p = pd.read_csv(FIG / "retornos_por_periodo.csv")
lin = [r"\begin{table}[htbp]", r"\centering", r"\small",
       r"\caption{Retorno real medio por trimestre, en porcentaje, según el período}", r"\label{tab:periodos}",
       r"\begin{tabular}{lccccc}", r"\toprule",
       r"Período & Trim. & Pesos & Oficial & MEP & Corr. pesos-MEP \\", r"\midrule"]
for _, r in p.iterrows():
    lin.append(f"{r.periodo} & {int(r.N)} & {num(r.pesos, 2)} & {num(r.oficial, 2)} & {num(r.mep, 2)} & {num(r.corr_pesos_mep, 2)}" + r" \\")
lin += [r"\bottomrule", r"\end{tabular}", r"\par\medskip",
        r"\begin{minipage}{0.95\linewidth}\footnotesize Retornos reales ex post, calculados con promedios trimestrales. Antes de 2018T4 no hay serie del MEP y se usa el oficial. Fuente: elaboración propia con datos de INDEC, BCRA y argentinadatos.com.\end{minipage}",
        r"\end{table}"]
(OUT / "tab_periodos.tex").write_text("\n".join(lin) + "\n", encoding="utf-8")
print((OUT / "tab_regresiones.tex").read_text())
