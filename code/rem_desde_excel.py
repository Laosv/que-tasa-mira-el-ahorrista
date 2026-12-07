import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data_raw"

d = pd.read_excel(RAW / "rem_historico_bcra.xlsx", sheet_name="Base de Datos Completa", header=1).iloc[:, :5]
d.columns = ["fecha", "variable", "ref", "periodo", "mediana"]
d = d[d.ref.isin(["$/USD", "var. % mensual"])].copy()
d["periodo"] = pd.to_datetime(d.periodo, errors="coerce")
d = d.dropna(subset=["periodo"])
d["mes"] = d.fecha.dt.to_period("M").dt.to_timestamp()
d["k"] = (d.periodo.dt.year - d.mes.dt.year) * 12 + (d.periodo.dt.month - d.mes.dt.month)
d = d[d.k.between(1, 3)]

tcn = d[d.variable == "Tipo de cambio nominal"].pivot_table(index="mes", columns="k", values="mediana")
tcn.columns = ["tcn_t1", "tcn_t2", "tcn_t3"]
tcn.rename_axis("indice_tiempo").to_csv(RAW / "rem_tcn.csv")

ipc_nac = d[d.variable == "Precios minoristas (IPC nivel general; INDEC)"]
ipc_gba = d[d.variable == "Precios minoristas (IPC nivel general-GBA; INDEC)"]
ipc = pd.concat([ipc_gba[~ipc_gba.mes.isin(ipc_nac.mes)], ipc_nac])
ipc = ipc.pivot_table(index="mes", columns="k", values="mediana") / 100
ipc.columns = ["ipc_t1", "ipc_t2", "ipc_t3"]
ipc.rename_axis("indice_tiempo").to_csv(RAW / "rem_ipc.csv")

print(tcn.tail(3).round(1))
print(ipc.tail(3).round(4))
print("TCN:", tcn.index.min().date(), "a", tcn.index.max().date(), "| IPC:", ipc.index.min().date(), "a", ipc.index.max().date(), "| faltantes IPC:", int(ipc.isna().sum().sum()))
