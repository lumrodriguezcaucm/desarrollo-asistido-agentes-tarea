# Kivora pipeline

Pipeline diario de ventas de una tienda online: transforma las carpetas de `data/inbox/` en `output/daily_sales.csv` y `output/top_customers.csv` (Python 3.12, solo biblioteca estándar + SQLite). Contexto: `README.md`, `docs/sources.md`, `docs/data-contracts/daily_sales.md`, `docs/analysis.md`.

## Sesiones

Al empezar una sesión, lee docs/progress.md. Al terminar, actualízalo.

## Comandos

- Entorno: `uv sync` una vez; después todo se lanza con `uv run`.
- Ejecutar: `uv run python tasks.py run` (equivale a `uv run python -m kivora --inbox data/inbox --reference data/reference --out output`)
- Tests: `uv run python tasks.py test` (pytest; `unittest` no encuentra ninguno)
- Comprobaciones básicas de `output/`: `uv run python tasks.py check` (solo mira columnas y que `gross_amount` no sea negativo)

## Estructura

- Código en `kivora/`; transformaciones SQL en `sql/` (`staging` → `daily_sales` → `top_customers`); tests en `tests/`.
- Marcas de tiempo en UTC. Los importes vienen en la moneda del pedido (EUR, GBP, USD), no siempre en euros; la tabla de cambio es `data/reference/fx_rates.csv`.

## No se toca

- `data/inbox/` y `deliveries/`: no se modifican nunca. Los problemas del origen se resuelven en el pipeline.
- La interfaz `uv run python -m kivora --inbox --reference --out` y sus valores por defecto no cambian.
- `output/` se regenera; no se edita a mano ni se versiona.

## Cómo se cambia

Los cambios se especifican antes en `openspec/` (flujo `/opsx:propose`, `/opsx:apply`, `/opsx:archive`): primero el cambio en `openspec/changes/`, luego el código. Las especificaciones vigentes van en `openspec/specs/` y los artefactos en español (`openspec/config.yaml`).

## Estado conocido

`daily_sales` hoy NO cumple su contrato (moneda sin convertir, fecha UTC en vez de `Europe/Madrid`, país vacío en vez de `UNKNOWN`, `gross_amount` sin dos decimales fijos, entre otros; `top_customers` también suma sin convertir moneda; ver `docs/analysis.md`). Los tests actuales pasan igualmente: no son prueba de que el contrato se cumpla.

## Terminado significa

Tests en verde, `uv run python tasks.py check` sin fallos y el comportamiento contrastado con el contrato de datos, no solo con los tests existentes.
