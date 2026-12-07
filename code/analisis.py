import numpy as np
import pandas as pd
import statsmodels.api as sm
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data_raw"
FIG = ROOT / "fig"


def leer(nombre):
    return pd.read_csv(RAW / nombre, parse_dates=["indice_tiempo"]).set_index("indice_tiempo")


df = leer("series_trimestrales.csv")
df["tna_pf_usd"] = df["tna_pf_usd"].ffill()
df = df.join(leer("tc_diario_rango_trimestral.csv")).join(leer("mep_trimestral.csv")).join(leer("blue_trimestral.csv"))

# Before 2018Q4 there is no MEP series; with no cepo, MEP and official moved together
pre = df.mep_prom.isna()
df.loc[pre, "mep_prom"] = df.loc[pre, "tc"]
df.loc[pre, "mep_max"] = df.loc[pre, "tc_max"]
df.loc[pre, "mep_min"] = df.loc[pre, "tc_min"]

d = pd.DataFrame(index=df.index)
d["dc"] = np.log(df.consumo_privado).diff()
d["pi"] = np.log(df.ipc).diff()
d["dev"] = np.log(df.tc).diff()
d["dev_mep"] = np.log(df.mep_prom).diff()
d["dev_blue"] = np.log(df.blue_prom).diff()
d["i_p"] = 3 * np.log(1 + df.tna_pf_pesos / 1200)
d["i_u"] = 3 * np.log(1 + df.tna_pf_usd / 1200)
d["r_pesos"] = d.i_p - d.pi
d["r_colchon"] = d.dev - d.pi
d["r_colchon_mep"] = d.dev_mep - d.pi
d["r_colchon_blue"] = d.dev_blue - d.pi
d["r_deposito"] = d.i_u + d.dev - d.pi
d["dw"] = np.log(df.salarios).diff() - d.pi
d["vol"] = np.log(df.tc_max / df.tc_min)
d["vol_mep"] = np.log(df.mep_max / df.mep_min)
d["brecha"] = np.log(df.mep_prom / df.tc)

# Expected returns from the BCRA REM: survey of the last month of the previous quarter
tcn = leer("rem_tcn.csv")
ipc = leer("rem_ipc.csv")
ipc["ipc_t2"] = ipc["ipc_t2"].fillna((ipc.ipc_t1 + ipc.ipc_t3) / 2)
for q in d.index:
    m = q - pd.DateOffset(months=1)
    prev = q - pd.DateOffset(months=3)
    if m in tcn.index and prev in df.index:
        d.loc[q, "e_dev"] = np.log(tcn.loc[m, ["tcn_t1", "tcn_t2", "tcn_t3"]].mean() / df.loc[prev, "tc"])
    if m in ipc.index:
        d.loc[q, "e_pi"] = np.log(1 + ipc.loc[m, ["ipc_t1", "ipc_t2", "ipc_t3"]]).sum()
d["e_r_pesos"] = d.i_p - d.e_pi
d["e_r_colchon"] = d.e_dev - d.e_pi

d = d.loc["2017-04-01":"2026-04-01"].copy()
d["q"] = d.index.to_period("Q").astype(str)
d.to_csv(RAW / "base_trimestral.csv")

covid = d.q.isin(["2020Q2", "2020Q3"])
m = d[~covid]


def ols(y, cols, data):
    data = data.dropna(subset=[y] + cols)
    return sm.OLS(data[y], sm.add_constant(data[cols])).fit(cov_type="HAC", cov_kwds={"maxlags": 2})


specs = {
    "(1) oficial, ex post": ["r_pesos", "r_colchon"],
    "(2) oficial + salario": ["r_pesos", "r_colchon", "dw"],
    "(3) MEP, ex post": ["r_pesos", "r_colchon_mep"],
    "(4) blue, ex post": ["r_pesos", "r_colchon_blue"],
    "(5) REM, esperado": ["e_r_pesos", "e_r_colchon"],
    "(6) REM + volatilidad": ["e_r_pesos", "e_r_colchon", "vol"],
    "(7) MEP + salario + volatilidad": ["r_pesos", "r_colchon_mep", "dw", "vol_mep"],
}
res = {k: ols("dc", v, m) for k, v in specs.items()}
res["(8) desde 2024T1, oficial"] = ols("dc", ["r_pesos", "r_colchon"], d.loc["2024-01-01":])
res["(9) desde 2024T1, MEP"] = ols("dc", ["r_pesos", "r_colchon_mep"], d.loc["2024-01-01":])

rows = []
for k, r in res.items():
    for v in r.params.index:
        rows.append([k, v, r.params[v], r.bse[v], r.pvalues[v]])
    rows.append([k, "N", r.nobs, np.nan, np.nan])
    rows.append([k, "R2", r.rsquared, np.nan, np.nan])
tab = pd.DataFrame(rows, columns=["modelo", "variable", "coef", "se", "p"])
tab.to_csv(FIG / "tabla_mco.csv", index=False)
print(tab.round(3).to_string(index=False))

# Two-household mapping: b1 = theta/sigma, b2 = (1 - theta)/sigma
for k in ["(1) oficial, ex post", "(3) MEP, ex post", "(5) REM, esperado"]:
    p = res[k].params
    b1, b2 = p.iloc[1], p.iloc[2]
    print(k, "theta implicito", round(b1 / (b1 + b2), 2), "sigma implicito", round(1 / (b1 + b2), 2))

# Do the two assets pay the same? Mean real return by period (percent per quarter)
per = {
    "2017T2-2019T3 (sin cepo)": ("2017-04-01", "2019-07-01"),
    "2019T4-2023T4 (cepo)": ("2019-10-01", "2023-10-01"),
    "2024T1-2026T2 (estabilización)": ("2024-01-01", "2026-04-01"),
}
cmp = []
for nombre, (a, b) in per.items():
    s = d.loc[a:b]
    cmp.append([nombre, len(s)] + [100 * s[c].mean() for c in ["r_pesos", "r_colchon", "r_colchon_mep", "r_colchon_blue", "e_r_pesos", "e_r_colchon"]]
               + [s.r_pesos.corr(s.r_colchon_mep)])
cmp = pd.DataFrame(cmp, columns=["periodo", "N", "pesos", "oficial", "mep", "blue", "pesos_esperado", "oficial_esperado", "corr_pesos_mep"])
cmp.to_csv(FIG / "retornos_por_periodo.csv", index=False)
print(cmp.round(2).to_string(index=False))

# Stabilization subsample (very short): correlations only
s = d.loc["2024-01-01":]
print("Desde 2024T1, N =", len(s))
print(s[["dc", "r_pesos", "r_colchon", "r_colchon_mep", "dw"]].corr().round(2).loc["dc"])

# Can each return be anticipated with information from t-2?
z = d.copy()
Z = []
for v in ["r_pesos", "r_colchon", "pi", "dw"]:
    z[v + "_l2"] = z[v].shift(2)
    Z.append(v + "_l2")
z = z.dropna(subset=Z)
z = z[~z.q.isin(["2020Q2", "2020Q3"])]
for v in ["r_pesos", "r_colchon", "r_colchon_mep"]:
    fs = sm.OLS(z[v], sm.add_constant(z[Z])).fit()
    print(v, "F con info de t-2:", round(fs.fvalue, 2), "N", int(fs.nobs))

# REM forecast quality for the dollar
e = m.dropna(subset=["e_r_colchon"])
print("corr retorno oficial realizado vs esperado REM:", round(e.r_colchon.corr(e.e_r_colchon), 2), "N", len(e))

# Theta from stocks
dep_usd = df.loc["2026-04-01", "dep_usd_priv_pesos"] / df.loc["2026-04-01", "tc"]
theta_base = dep_usd / (dep_usd + 268824)
theta_alt = dep_usd / (dep_usd + 170000)
print("depositos USD privados 2026T2 (MM USD):", round(dep_usd), "theta base:", round(theta_base, 3), "alt:", round(theta_alt, 3))


def predict(theta, sigma, rD, rC, data=d):
    x = (theta * data[rD] + (1 - theta) * data[rC]) / sigma
    const = (data.loc[~covid, "dc"] - x[~covid]).mean()
    return const + x


d["pred_base"] = predict(theta_base, 2, "r_pesos", "r_colchon")
d["pred_todos_D"] = predict(1.0, 2, "r_pesos", "r_colchon")
d["pred_mep"] = predict(theta_base, 2, "r_pesos", "r_colchon_mep")
d["pred_rem"] = predict(theta_base, 2, "e_r_pesos", "e_r_colchon")
fit = []
for c in ["pred_base", "pred_todos_D", "pred_mep", "pred_rem"]:
    ok = (~covid) & d[c].notna()
    err = (d.dc - d[c])[ok]
    fit.append([c, ok.sum(), np.corrcoef(d.dc[ok], d[c][ok])[0, 1], np.sqrt((err ** 2).mean()), np.sqrt(((d.dc[ok] - d.dc[ok].mean()) ** 2).mean())])
print(pd.DataFrame(fit, columns=["modelo", "N", "corr", "rmse", "rmse_constante"]).round(4).to_string(index=False))

d.to_csv(RAW / "base_con_predicciones.csv")

# Monthly: real value of savings since the start of the stabilization (end of December 2023 = 100)
mm = leer("mensual_desde_2023.csv").join(leer("mep_fin_mes.csv")).join(leer("blue_fin_mes.csv"))
mm = mm.loc["2023-12-01":"2026-09-01"]
pi_m = np.log(mm.ipc).diff()
idx = pd.DataFrame(index=mm.index)
idx["pesos"] = (np.log(1 + mm.tna_pf_pesos / 1200) - pi_m)
idx["oficial"] = np.log(mm.tc_fin_mes).diff() - pi_m
idx["mep"] = np.log(mm.mep_fin_mes).diff() - pi_m
idx["blue"] = np.log(mm.blue_fin_mes).diff() - pi_m
idx.iloc[0] = 0
idx = 100 * np.exp(idx.cumsum())
idx.to_csv(RAW / "indice_real_desde_dic2023.csv")
print(idx.round(1).iloc[[0, 6, 12, 18, 24, 30, -1]])
