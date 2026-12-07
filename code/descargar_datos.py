import io
import json
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data_raw"
RAW.mkdir(exist_ok=True)
API = "https://apis.datos.gob.ar/series/api/series"


def serie(ids, nombres, **params):
    q = {"ids": ",".join(ids), "format": "csv", "limit": 1000, **params}
    url = API + "?" + "&".join(f"{k}={v}" for k, v in q.items())
    with urllib.request.urlopen(url) as r:
        df = pd.read_csv(io.StringIO(r.read().decode("utf-8")))
    df.columns = ["indice_tiempo"] + nombres
    return df


trim = dict(collapse="quarter", collapse_aggregation="avg", start_date="2016-10-01")
a = serie(["3.2_DGCP_D_2004_T_27", "148.3_INIVELNAL_DICI_M_26", "92.1_TCV_0_0_21", "149.1_TL_INDIIOS_OCTU_0_21"],
          ["consumo_privado", "ipc", "tc", "salarios"], **trim)
b = serie(["89.1_TIPF35D_0_0_35", "174.1_T_INTERUS_0_0_43"], ["tna_pf_pesos", "tna_pf_usd"], **trim)
c = serie(["90.1_DTDPRI_0_0_33", "90.1_DET_DESAGRIV_0_0_37"], ["dep_usd_priv_pesos", "pf_usd_priv"], **trim)
a.merge(b, how="outer").merge(c, how="outer").to_csv(RAW / "series_trimestrales.csv", index=False)

mx = serie(["92.2_TIPO_CAMBIION_0_0_21_24"], ["tc_max"], collapse="quarter", collapse_aggregation="max", start_date="2016-10-01")
mn = serie(["92.2_TIPO_CAMBIION_0_0_21_24"], ["tc_min"], collapse="quarter", collapse_aggregation="min", start_date="2016-10-01")
mx.merge(mn).to_csv(RAW / "tc_diario_rango_trimestral.csv", index=False)


fin = dict(collapse="month", collapse_aggregation="end_of_period", start_date="2023-06-01")
m1 = serie(["148.3_INIVELNAL_DICI_M_26"], ["ipc"], **fin)
m2 = serie(["92.2_TIPO_CAMBIION_0_0_21_24"], ["tc_fin_mes"], **fin)
m3 = serie(["89.1_TIPF35D_0_0_35", "174.1_T_INTERUS_0_0_43"], ["tna_pf_pesos", "tna_pf_usd"], **fin)
m1.merge(m2, how="outer").merge(m3, how="outer").to_csv(RAW / "mensual_desde_2023.csv", index=False)

# Dólar MEP (bolsa) y blue: precio de venta diario de argentinadatos.com
for casa, nombre in [("bolsa", "mep"), ("blue", "blue")]:
    req = urllib.request.Request(f"https://api.argentinadatos.com/v1/cotizaciones/dolares/{casa}", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as r:
        d = pd.DataFrame(json.load(r))
    d["fecha"] = pd.to_datetime(d.fecha)
    d = d[(d.fecha >= "2016-10-01") & d.venta.notna()].set_index("fecha").venta
    q = d.groupby(d.index.to_period("Q")).agg(["mean", "max", "min"]).round(3)
    q.index = q.index.to_timestamp()
    q.columns = [f"{nombre}_prom", f"{nombre}_max", f"{nombre}_min"]
    q.rename_axis("indice_tiempo").to_csv(RAW / f"{nombre}_trimestral.csv")
    m = d.groupby(d.index.to_period("M")).last()
    m.index = m.index.to_timestamp()
    m.loc["2023-06-01":].rename(f"{nombre}_fin_mes").rename_axis("indice_tiempo").to_csv(RAW / f"{nombre}_fin_mes.csv")

print("Listo: series guardadas en", RAW)
