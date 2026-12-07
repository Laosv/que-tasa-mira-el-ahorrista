# ¿Qué tasa mira el ahorrista argentino?

Código y datos para replicar el trabajo final de Macroeconomía III (Maestría en Economía, UCEMA, primavera de 2026): "¿Qué tasa mira el ahorrista argentino? Consumo, tasa en pesos y retorno del dólar, 2017-2026", de Estanislao Villamarin.

El trabajo estima una ecuación de Euler con dos tipos de hogares (uno que usa el banco y otro que ahorra en dólares en efectivo) con datos trimestrales de 2017 a 2026, y compara el efecto de la tasa real en pesos con el del retorno real del dólar oficial, MEP y blue.

El paper está en `paper/paper.pdf`.

## Cómo replicarlo

Requiere Python 3.10 o superior.

```bash
pip install -r requirements.txt
python code/descargar_datos.py   # opcional: vuelve a bajar las series de las APIs
python code/rem_desde_excel.py   # arma las expectativas a partir del Excel del REM
python code/analisis.py          # arma la base, corre las regresiones y calcula theta
python code/figuras.py           # genera las figuras en fig/
python code/tablas.py            # genera los cuadros en LaTeX en paper/
```

Después, compilar `paper/paper.tex` con pdflatex (dos pasadas).

Las series usadas en el paper ya están en `data_raw/`, tal como se bajaron entre el 3 y el 4 de diciembre de 2026. Si se vuelven a bajar, los números pueden cambiar levemente por revisiones de las fuentes.

## Estructura

| Carpeta | Contenido |
| --- | --- |
| `data_raw/` | Series descargadas y bases armadas por `analisis.py` |
| `code/` | Scripts de descarga, análisis, figuras y cuadros |
| `fig/` | Figuras del paper y resultados en CSV (`tabla_mco.csv`, `retornos_por_periodo.csv`) |
| `paper/` | Código LaTeX, cuadros y PDF del paper |

## Fuentes

| Serie | Fuente | Identificador |
| --- | --- | --- |
| Consumo privado desestacionalizado, pesos de 2004 | INDEC | `3.2_DGCP_D_2004_T_27` |
| IPC nacional | INDEC | `148.3_INIVELNAL_DICI_M_26` |
| Índice de salarios, total | INDEC | `149.1_TL_INDIIOS_OCTU_0_21` |
| Tasa de plazo fijo de 30 a 59 días, pesos | BCRA | `89.1_TIPF35D_0_0_35` |
| Tasa de plazo fijo de 30 a 59 días, dólares | BCRA | `174.1_T_INTERUS_0_0_43` |
| Tipo de cambio oficial (promedio y diario) | BCRA | `92.1_TCV_0_0_21`, `92.2_TIPO_CAMBIION_0_0_21_24` |
| Depósitos privados en dólares | BCRA | `90.1_DTDPRI_0_0_33` |
| Inflación y tipo de cambio esperados (REM, mediana) | BCRA | Archivo histórico `data_raw/rem_historico_bcra.xlsx` |
| Dólar MEP y blue | argentinadatos.com | API `/v1/cotizaciones/dolares/{bolsa,blue}` |
| Billetes y depósitos en moneda extranjera fuera del sistema | INDEC, posición de inversión internacional, 2T 2026 | US$ 268.824 millones (cargado a mano en `analisis.py`) |

Las series del INDEC y del BCRA se bajan de la API de Series de Tiempo de datos.gob.ar (https://apis.datos.gob.ar/series/api/).

## Notas

- Antes de 2018T4 no hay serie del MEP; como no había cepo, se usa el tipo de cambio oficial.
- La tasa de plazo fijo en dólares de 2026T2 no está publicada y se repite la de 2026T1.
- El REM sale del archivo histórico del BCRA (bajado a mano el 5 de diciembre de 2026, encuestas de junio de 2016 a noviembre de 2026). `code/rem_desde_excel.py` arma con él `rem_tcn.csv` y `rem_ipc.csv`.
