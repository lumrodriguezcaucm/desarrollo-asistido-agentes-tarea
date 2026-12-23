# daily-sales Specification

## Purpose

Describe cómo genera hoy el pipeline la tabla `daily_sales` (`output/daily_sales.csv`, ventas por día y país para el cuadro de mando de Dirección Comercial), tal como la calculan `sql/staging.sql` y `sql/daily_sales.sql`, **defectos incluidos**. No describe lo que promete el contrato (`docs/data-contracts/daily_sales.md`), sino lo que el código hace. Sirve de línea base para que los cambios posteriores se especifiquen como diferencias sobre ella. Cada defecto indica el punto del contrato que incumple, citado por línea del contrato. Origen: `docs/analysis.md`; los escenarios usan cifras de `data/inbox/` (2026-09-01 a 2026-09-03) y, cuando el caso no existe en esos datos, datos temporales fuera del repositorio.

## Requirements

### Requirement: Grano y columnas de la salida

El pipeline SHALL producir `output/daily_sales.csv` con una fila por combinación de `sales_date` y `country`, con las columnas `sales_date`, `country`, `orders_count` y `gross_amount` en ese orden, ordenadas por `sales_date` y después por `country` (`sql/daily_sales.sql:18-19`). Cumple el contrato (L.7-9 y L.11-18, salvo el formato de `gross_amount`, ver su requisito).

#### Scenario: Salida sobre los tres días iniciales
- **WHEN** se ejecuta `uv run python -m kivora` sobre `data/inbox/` con los días 2026-09-01, 2026-09-02 y 2026-09-03
- **THEN** `daily_sales.csv` tiene la cabecera `sales_date,country,orders_count,gross_amount` y 16 filas de datos
- **AND** la primera fila es `2026-09-01,,3,314.95` y la segunda `2026-09-01,ES,15,1675.06`

### Requirement: Eliminación de duplicados exactos de pedidos

El pipeline SHALL descartar en staging las filas de pedido idénticas en todas sus columnas (`SELECT DISTINCT`, `sql/staging.sql:6`), de modo que un pedido reenviado sin cambios cuente una sola vez. Es un comportamiento correcto, pero solo cubre el duplicado exacto: no resuelve versiones distintas del mismo pedido (ver "Última versión del pedido").

#### Scenario: Pedidos reenviados idénticos
- **WHEN** se cargan los tres días iniciales, donde `raw_orders` tiene 70 filas y K-10059 llega dos veces el 2026-09-01 y K-10060 llega el 2026-09-02 y el 2026-09-03
- **THEN** `stg_orders` tiene 68 pedidos y cada uno de esos dos pedidos cuenta una vez

### Requirement: Definición de venta

El pipeline SHALL contar un pedido como venta cuando su `status` es distinto de `cancelled` y tiene al menos un pago con `status = captured` (`sql/daily_sales.sql:12-14,17`). Cumple el contrato (L.24-25) en lo que se evalúa por fila; la parte "última versión" (L.22) no se cumple (ver su requisito).

#### Scenario: Pedido con todos los pagos fallidos
- **WHEN** el pedido K-10062 (99,00 EUR, cliente C024, 2026-09-02) tiene dos pagos `failed` (P-30066 y P-30067) y ninguno `captured`
- **THEN** K-10062 no cuenta como venta: hay 68 pedidos en staging y 67 ventas, y la suma de `orders_count` es 67

Nota: en los datos actuales no hay ningún pedido `cancelled`, así que la exclusión por estado no tiene un caso real; se apoya en el filtro `o.status <> 'cancelled'`.

### Requirement: Fecha de venta en UTC

El pipeline SHALL asignar `sales_date` con los diez primeros caracteres de `created_at`, es decir, el día en UTC (`sql/staging.sql:14`, `sql/daily_sales.sql:7`). **Defecto: incumple el contrato L.15**, que exige el día natural en `Europe/Madrid`. Ningún código del pipeline convierte zonas horarias.

#### Scenario: Pedido de madrugada en Madrid
- **WHEN** K-10053 se crea el `2026-09-01T22:10:55Z` (las 00:10:55 del 2026-09-02 en Madrid)
- **THEN** la venta cuenta en `sales_date = 2026-09-01`, no en `2026-09-02`
- **AND** lo mismo ocurre con K-10054 (`2026-09-01T23:35:33Z`), K-10055 (`2026-09-02T22:47:11Z`, debería ir al 2026-09-03) y K-10056 (`2026-09-03T23:05:49Z`, debería ir al 2026-09-04): 4 ventas en el día equivocado

### Requirement: País del cliente sin valor por defecto

El pipeline SHALL tomar `country` tal cual viene en `customers.csv` (`sql/daily_sales.sql:8`), de modo que un cliente sin país informado produce `country` vacío. **Defecto: incumple el contrato L.16**, que exige `UNKNOWN` cuando el cliente no tiene país.

#### Scenario: Clientes sin país en los datos reales
- **WHEN** las ventas K-10005 (68,29, C019), K-10009 (166,04, C007) y K-10066 (80,62, C007) del 2026-09-01 pertenecen a clientes con país vacío
- **THEN** `daily_sales.csv` contiene `2026-09-01,,3,314.95` (68,29 + 166,04 + 80,62) en lugar de una fila `UNKNOWN`
- **AND** hay 3 filas con país vacío en total (2026-09-01, 2026-09-02 y 2026-09-03), con 5 ventas

### Requirement: Unión con clientes

El pipeline SHALL unir cada pedido con `stg_customers` por `customer_id` con un `JOIN` interno (`sql/daily_sales.sql:15-16`), sin tratar clientes ausentes ni con varias versiones (`sql/staging.sql:19`). **Defecto: incumple el contrato L.16** (un cliente sin ficha debería ir a `UNKNOWN`) **y L.27** (un cliente con dos versiones duplica sus pedidos).

#### Scenario: Pedido de un cliente ausente (datos temporales)
- **WHEN** el pedido E1 (20,00 EUR, pago `captured`) es del cliente C999, que no está en `customers.csv`
- **THEN** `daily_sales.csv` no tiene ninguna fila: la venta desaparece en lugar de salir como `UNKNOWN`

#### Scenario: Cliente con dos versiones (datos temporales)
- **WHEN** el cliente C2 llega con país `ES` el día 1 y con país `FR` el día 2, y tiene un pedido D1 de 30,00 EUR
- **THEN** `daily_sales.csv` contiene `2026-09-01,ES,1,30.0` y `2026-09-01,FR,1,30.0`: un solo pedido cuenta dos veces

Nota: con los datos actuales no se manifiesta (todos los pedidos tienen cliente y cada cliente tiene una sola versión); por eso los dos escenarios usan datos temporales.

### Requirement: Cada venta cuenta una sola vez

El pipeline SHALL calcular `orders_count` con `COUNT(*)` sobre la unión de pedidos y pagos `captured` (`sql/daily_sales.sql:9,12-14`). **Defecto: incumple el contrato L.27**, que exige contar cada venta una sola vez tenga los pagos que tenga: un pedido con dos pagos `captured` aparece en dos filas de la unión y se cuenta (y suma) dos veces. Con los datos actuales no se manifiesta (ningún pedido tiene dos pagos `captured`).

#### Scenario: Pedido con dos pagos cobrados (datos temporales)
- **WHEN** el pedido B1 (50,00 EUR, cliente C1 de ES, 2026-09-01) tiene dos pagos `captured` (P1 con tarjeta y P2 con PayPal)
- **THEN** `daily_sales.csv` contiene `2026-09-01,ES,2,100.0`, en lugar de `2026-09-01,ES,1,50.00`

### Requirement: Última versión del pedido

El pipeline SHALL conservar todas las versiones distintas de un pedido: staging solo elimina filas idénticas (`sql/staging.sql:6`) y `updated_at` no se usa para elegir la última (`grep updated_at sql/` solo da la lista de columnas, `sql/staging.sql:10`). **Defecto: incumple el contrato L.22**, que exige evaluar el pedido en su última versión (junto con L.24-25).

#### Scenario: Pedido cancelado al día siguiente (datos temporales)
- **WHEN** el pedido A1 (100,00 EUR, `confirmed`, pago `captured`) llega el día 1 y se reenvía el día 2 con `updated_at` posterior y `status = cancelled`
- **THEN** `stg_orders` tiene 2 filas de A1 y `daily_sales.csv` contiene `2026-09-01,ES,1,100.0`, cuando por contrato A1 no es una venta

Nota: con los datos actuales no se manifiesta (cada `order_id` tiene una sola versión); el escenario usa datos temporales.

### Requirement: Importes sin convertir a euros

El pipeline SHALL sumar `total_amount` tal como viene, en la moneda del pedido (`sql/daily_sales.sql:10`); `ref_fx_rates` se carga pero ninguna consulta de `sql/` la usa. **Defecto: incumple el contrato L.31-32** (importe en EUR con `fx_rates.csv`) **y la garantía L.39-40** (la suma de `gross_amount` coincide con la suma de las ventas en EUR).

#### Scenario: Total de los tres días con GBP y USD
- **WHEN** se ejecuta sobre los tres días iniciales, con 67 ventas (52 en EUR, 8 en GBP y 7 en USD)
- **THEN** la suma de `gross_amount` es 7840,72, mientras que la suma de las ventas en EUR es 7905,15: 64,43 EUR de diferencia

#### Scenario: Venta en dólares
- **WHEN** K-10054 (136,57 USD, cliente de US, tipo 0,92) es la única venta de US del 2026-09-01
- **THEN** `daily_sales.csv` contiene `2026-09-01,US,1,136.57`, cuando el importe en EUR es 125,64 (y, por el defecto de fecha, iría al 2026-09-02)

### Requirement: Formato de gross_amount

El pipeline SHALL redondear `gross_amount` con `ROUND(SUM(total_amount), 2)` (`sql/daily_sales.sql:10`) y exportarlo con el módulo `csv` de Python, que escribe el número real sin fijar decimales (`kivora/pipeline.py:17-23`). **Defecto: incumple el contrato L.18**, que pide un decimal con dos decimales: un importe redondo sale con un solo decimal.

#### Scenario: Importe redondo
- **WHEN** la única venta de PT del 2026-09-01 es de 201,00 EUR
- **THEN** `daily_sales.csv` contiene `2026-09-01,PT,1,201.0`, en lugar de `2026-09-01,PT,1,201.00`

### Requirement: Moneda sin tipo de cambio

El pipeline SHALL no comprobar la moneda de los pedidos contra `fx_rates.csv`: un pedido en una moneda que no está en la tabla se trata como cualquier otro, con su importe sin convertir, y no se emite ningún aviso. **Defecto: incumple el contrato L.34-35**, que exige no usar ese registro e informar de él. Con los datos actuales no se manifiesta (todas las monedas, EUR, GBP y USD, están en la tabla).

#### Scenario: Pedido en francos suizos (datos temporales)
- **WHEN** el pedido F1 (40,00 CHF, pago `captured`, cliente C1 de ES) llega y CHF no está en `fx_rates.csv`
- **THEN** `daily_sales.csv` contiene `2026-09-01,ES,1,40.0` (se cuenta como 40,00 EUR), el pipeline termina con código 0 y no informa de F1

### Requirement: Determinismo de la salida

El pipeline SHALL generar el mismo `daily_sales.csv` byte a byte en dos ejecuciones sobre los mismos datos: la base se recrea en cada ejecución (`kivora/pipeline.py:30-31`) y la consulta tiene `ORDER BY` (`sql/daily_sales.sql:19`). Cumple el contrato (L.41).

#### Scenario: Dos ejecuciones seguidas
- **WHEN** se ejecuta dos veces `uv run python -m kivora` sobre los tres días iniciales, con salidas distintas
- **THEN** `cmp` de los dos `daily_sales.csv` no muestra diferencias
