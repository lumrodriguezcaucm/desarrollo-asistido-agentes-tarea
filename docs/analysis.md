# Análisis del repositorio (KIV-100)

Análisis en solo lectura. El pipeline se ejecutó con `--out` fuera del repositorio. Cada afirmación lleva archivo y línea, o el comando que la demuestra. Lo no observado en los datos se marca como **latente** (suposición fundada en el código).

## 1. Qué hace el pipeline

1. `python tasks.py run` llama a `python -m kivora` (`tasks.py:42-44`). Opciones `--inbox`, `--reference`, `--out` (`kivora/__main__.py:19-23`).
2. `pipeline.run` borra `output/warehouse.db` si existe y crea una nueva (`kivora/pipeline.py:29-32`).
3. `ingest.load_inbox` carga `orders`, `customers` y `payments` de cada carpeta de día como texto en `raw_*`, con la carpeta en `_day` (`kivora/ingest.py:19-34`). No limpia nada.
4. `ingest.load_reference` carga `fx_rates.csv` en `ref_fx_rates` (`kivora/ingest.py:37-42`).
5. Se ejecutan `staging.sql`, `daily_sales.sql` y `top_customers.sql` en ese orden (`kivora/pipeline.py:13,36-37`).
6. Se exportan `daily_sales.csv` y `top_customers.csv` (`kivora/pipeline.py:14,38-39`).

Dos ejecuciones dan los mismos ficheros: `uv run python -B -m kivora --out <scratch>/d1`, igual con `d2`, y `cmp d1/daily_sales.csv d2/daily_sales.csv` y `cmp d1/top_customers.csv d2/top_customers.csv` sin diferencias.

## 2. ¿`daily_sales` cumple su contrato? No

| Contrato (`docs/data-contracts/daily_sales.md`) | Código | Estado |
| --- | --- | --- |
| L.31-32: importe en EUR con `fx_rates` | `sql/daily_sales.sql:10` suma `total_amount` sin convertir. `grep rate_to_eur sql/` no encuentra nada: `ref_fx_rates` no se usa | Falla (observado) |
| L.15: día en `Europe/Madrid` | `sql/staging.sql:14` usa `substr(created_at,1,10)`, es decir, UTC. `grep -rn "ZoneInfo\|Madrid" kivora sql` no encuentra nada | Falla (observado) |
| L.18: `gross_amount` "con dos decimales" | `sql/daily_sales.sql:10` redondea con `ROUND(…, 2)` y `kivora/pipeline.py:21-23` exporta con `csv.writer`, que escribe el número real sin fijar decimales: un importe redondo sale con uno solo | Falla (observado) |
| L.16: país vacío → `UNKNOWN` | `sql/daily_sales.sql:8` usa `c.country` tal cual. En la salida, las líneas 2, 8 y 13 tienen país vacío | Falla (observado) |
| L.22: última versión del pedido | `sql/staging.sql:6` usa `SELECT DISTINCT`: solo quita duplicados exactos y no elige por `updated_at` | Falla (reproducido, caso A1) |
| L.27: cada venta una sola vez | `sql/daily_sales.sql:9,12-14`: `COUNT(*)` tras unir con pagos. Un pedido con dos pagos `captured` contaría dos veces | Falla (reproducido, caso A2) |
| L.34-35: moneda desconocida, no usar e informar | No hay control ni informe; un importe en CHF se cuenta como EUR | Falla (reproducido, caso A5) |
| Clientes | `sql/daily_sales.sql:15` es `JOIN` interno y `sql/staging.sql:19` usa `DISTINCT`: un cliente ausente quita el pedido y uno con dos versiones multiplica filas | Falla (reproducido, casos A3 y A4) |
| L.9: grano día y país | `sql/daily_sales.sql:18` | Cumple |
| L.24-25: no cancelado y con pago `captured` | `sql/daily_sales.sql:14,17` | Cumple |
| L.41: determinismo | `cmp` anterior | Cumple |

Efecto con los datos actuales (consulta de solo lectura sobre `warehouse.db`):

- 67 ventas válidas. Se suman 7840,72; convertidas a EUR serían 7905,15: **64,43 EUR de diferencia**. Pedidos únicos por moneda: **53 EUR, 8 GBP y 7 USD** (68 en total); de ellos son ventas 52 EUR, 8 GBP y 7 USD. `raw_orders` cuenta 9 GBP porque incluye una fila duplicada exacta: la primera versión de este análisis decía 9, y era un error.
  Comando: `uv run python -B -m kivora --out <scratch>/out3` y consulta de solo lectura sobre `<scratch>/out3/warehouse.db`:
  `raw_orders filas por moneda : [('EUR', 54), ('GBP', 9), ('USD', 7)]`
  `pedidos UNICOS por moneda   : [('EUR', 53), ('GBP', 8), ('USD', 7)]`
  `ventas validas unicas por moneda: [('EUR', 52), ('GBP', 8), ('USD', 7)]`
- **4 pedidos caen en el día equivocado**: K-10053, K-10054, K-10055 y K-10056 (22:10 a 23:35 UTC) son el día siguiente en Madrid.
- 3 filas de `daily_sales` con país vacío (5 ventas): clientes C007 y C019.
- **1 de las 16 filas no tiene dos decimales**: `2026-09-01,PT,1,201.0` (venta K-10013, 201,00 EUR, cliente C030). Comando: `uv run python -B -m kivora --out <scratch>/out4` y comprobar cada `gross_amount` con la expresión `\d+\.\d{2}` → `filas 16 sin dos decimales 1`. Las otras 15 cumplen por casualidad (p. ej. `1675.06`); cualquier importe que acabe en cero (150,50 saldría `150.5`) incumpliría igual.
- Los defectos latentes no se manifiestan con estos datos: 70 filas en `raw_orders` y 68 `order_id`, y las 2 sobrantes son duplicados exactos; no hay pedidos con dos pagos `captured`. Sí se reproducen con datos temporales (sección siguiente). Las entregas 1 y 2 pueden destaparlos.

### Efecto de la moneda en `top_customers`

`sql/top_customers.sql:8` también suma `total_amount` sin convertir. Comando: `uv run python -I -B <scratch>/verify.py <scratch>/out3` (compara `top_customers.csv` con el top calculado convirtiendo a EUR cada venta):

```text
top_customers actual : C004 947.72, C005 748.49, C003 643.98, C027 566.83, C024 437.91, C014 413.72, C012 409.99, C016 364.88, C025 341.25, C019 323.12
top_customers en EUR : C004 871.88, C005 748.49, C003 643.98, C027 566.83, C024 437.91, C014 413.72, C012 409.99, C025 399.27, C016 364.88, C019 323.12
mismo conjunto de 10 : True
mismo orden          : False
  importe distinto: C004 actual 947.72 EUR 871.88
  importe distinto: C025 actual 341.25 EUR 399.27
```

- Con los datos actuales entran los mismos 10 clientes, pero **cambia el orden** (C025 sube de la posición 9 a la 8) y **dos importes son erróneos**: C004 (pedidos en USD) sobrestima 75,84 EUR y C025 (pedidos en GBP) subestima 58,02 EUR.
- Con otros datos podría cambiar también quién entra en el top. Esto último es una suposición; no se ha observado.
- Nota: `top_customers` no tiene contrato en `docs/data-contracts/`; se mide contra el criterio del contrato de `daily_sales` (importes en EUR), que es el único que hay.

### Defectos latentes reproducidos con datos temporales

Comando: `uv run python -I -B <scratch>/latent.py <repo> <repo>/data/reference`. Para cada caso crea un `inbox` mínimo en un directorio temporal del sistema (fuera del repositorio), ejecuta `python -m kivora --inbox <tmp> --reference data/reference --out <tmp>` y muestra `daily_sales.csv`. Fecha de todos los pedidos: `2026-09-01T10:00:00Z`.

| Caso | Datos | Esperado por contrato | Resultado observado (`daily_sales.csv`) |
| --- | --- | --- | --- |
| A1 última versión | Pedido A1 (100,00 EUR, `confirmed`, pago `captured`) el día 1 y reenviado el día 2 con `updated_at` posterior y `status = cancelled` | 0 ventas | `2026-09-01,ES,1,100.0` (cuenta el pedido cancelado; `stg_orders` tiene 2 filas) |
| A2 dos pagos | Pedido B1 de 50,00 EUR con dos pagos `captured` | 1 venta, 50,00 | `2026-09-01,ES,2,100.0` |
| A3 cliente con dos versiones | Cliente C2 con `ES` el día 1 y `FR` el día 2; un pedido de 30,00 EUR | 1 venta, 30,00 | `2026-09-01,ES,1,30.0` y `2026-09-01,FR,1,30.0` (un pedido, dos filas) |
| A4 cliente ausente | Pedido de 20,00 EUR de C999, que no está en `customers` | 1 venta, 20,00, país `UNKNOWN` | sin filas (el pedido desaparece) |
| A5 moneda sin tipo | Pedido F1 de 40,00 CHF, no está en `fx_rates.csv` | 0 ventas y aviso del pedido F1 | `2026-09-01,ES,1,40.0` (se cuenta como 40,00 EUR; exit 0 y sin aviso) |

Los cinco casos terminan con código de salida 0 y sin ningún aviso, así que el fallo es silencioso. Con esto los defectos latentes de la tabla anterior pasan de suposición a **reproducidos** (el cambio de estado de "latente" a "reproducido" se aplica a las filas de última versión, pagos, clientes y moneda desconocida).

## 3. Qué comprueban los tests

`uv run python tasks.py test` → `4 passed`.

- `tests/test_pipeline.py:41-44`: el CSV tiene al menos una fila.
- `tests/test_pipeline.py:47-50`: `sales_date` tiene forma `AAAA-MM-DD`; no comprueba que el día sea el correcto.
- `tests/test_pipeline.py:53-63`: un duplicado exacto cuenta una vez, solo con EUR y ES.
- `tests/test_pipeline.py:66-75`: la suma de `gross_amount` es la suma de `total_amount` crudo. Fija el defecto de moneda: pasa por la misma razón por la que el pipeline incumple el contrato.

No comprueban: conversión de moneda, zona horaria, `UNKNOWN`, última versión, varios pagos `captured`, cancelados, moneda desconocida, clientes ausentes ni determinismo. `kivora/check.py:24-30` solo valida columnas y que `gross_amount` no sea negativo.

## 4. Fiabilidad de la documentación

El `CLAUDE.md` heredado tenía 4 líneas falsas de 5:

- `python run.py`: `run.py` no existe (`ls run.py`, `git ls-files`). Es `python tasks.py run` o `python -m kivora`.
- `python -m unittest discover tests`: `Ran 0 tests… NO TESTS RAN`; los tests son funciones de pytest. Es `python tasks.py test` (`tasks.py:49`).
- "Los importes ya vienen en euros": falso. `orders` trae `currency` (`kivora/ingest.py:7-8`, `docs/sources.md:22-23`) y hay pedidos en GBP y USD.
- "Las consultas SQL están en `queries/`": no existe; están en `sql/`.
- La salida en `output/` es cierta por defecto (`kivora/__main__.py:23`).

`README.md`, `docs/sources.md` y el contrato cuadran con el código (contrastados con `tasks.py` y `kivora/`).

## Límites

- Todos los comandos se ejecutaron con `uv run` (uv 0.11.24, Python 3.12.13). `uv run` no modificó `uv.lock` (`git status` solo mostró los archivos de documentación).
- Comandos con resultado: `uv run python tasks.py test` → `4 passed`; `uv run python -m unittest discover tests` → `Ran 0 tests… NO TESTS RAN`; dos ejecuciones de `uv run python -B -m kivora --out <scratch>/d1` y `d2` seguidas de `cmp` sobre `daily_sales.csv` y `top_customers.csv` → sin diferencias; `uv run python tasks.py check` → `OK`.
- `tasks.py check` lee el `output/` que ya existía en el repositorio (ignorado por git), no una salida nueva, así que su `OK` no prueba nada sobre la versión de datos actual y no detecta ninguno de los defectos anteriores.
- Los scripts de consulta (`verify.py`, `latent.py`) están en el scratchpad de la sesión, fuera del repositorio, y son temporales; el documento recoge sus resultados y los datos de cada caso para poder repetirlos. Los directorios de los casos A1 a A5 están en el directorio temporal del sistema.
- `<scratch>` abrevia el directorio temporal de la sesión; la salida de cada ejecución de `kivora` se escribió allí y no en `output/`.
- Los casos A1 a A5 usan un único pedido por caso, con datos inventados. Demuestran que el código falla en esa situación, no con qué frecuencia ocurre en producción.
- Para la moneda en `top_customers` se asume el criterio del contrato de `daily_sales`; `top_customers` no tiene contrato propio.
