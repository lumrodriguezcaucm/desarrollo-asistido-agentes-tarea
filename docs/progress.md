# Progreso

Estado a 2026-12-22. Reglas del proyecto en [`CLAUDE.md`](../CLAUDE.md); análisis y evidencias en [`analysis.md`](analysis.md); lista de control en [`checklist.md`](checklist.md); enunciado en [`../assignment.md`](../assignment.md).

## Fase actual

Fase 1 (KIV-100) cerrada: tag `phase-1` sobre `804eb18`. La fase 2 (KIV-101) no ha empezado: `data/inbox/` solo tiene los días 2026-09-01 a 2026-09-03 y `docs/tickets/` solo tiene `KIV-100.md`.

## Hecho (con commit)

- `710b4e1` OpenSpec 1.17.0 inicializado.
- `d047c5c` agente `supervisor` y `docs/checklist.md`.
- `5a7f783` `docs/analysis.md`, Respuesta de KIV-100 y `CLAUDE.md` verificado.
- `dd35657` `openspec/config.yaml` y `openspec/specs/daily-sales/spec.md` (11 requisitos, defectos incluidos).
- `58a84ea`, `9ca784a` defecto de formato de `gross_amount` añadido; corrección de una coma.
- `804eb18` puntos 1.1 a 1.9 marcados con evidencia (1.10 es el tag).

## En curso

Nada. Sin cambios sin commit al cerrar la sesión.

## Decisiones tomadas

- La spec `daily-sales` describe lo que el código hace hoy, no lo que promete el contrato; cada defecto cita su línea del contrato. Motivo: lo pide el enunciado (fase 1, ruta OpenSpec) y sirve de línea base.
- Defectos que los datos actuales no destapan: se reproducen con datos temporales fuera del repo (casos A1 a A5 de `analysis.md`). Motivo: `data/inbox/` no se modifica nunca.
- Los errores se corrigen con commits nuevos, no con `--amend`. Motivo: el historial es parte de la entrega y no se reescribe.
- Todos los comandos llevan `uv run`. Motivo: lo exige el enunciado.
- Ningún cambio en `kivora/`, `sql/` ni `tests/` en las fases 1 y 2. Motivo: es la condición de cierre de ambas (checklist 1.9 y 2.12).

## Pendiente o bloqueado

- Entrega: el enunciado habla de subir `main` y aquí solo hay `dev` y `master`; sin decidir cuál es la rama de entrega.
- `dev` y el tag `phase-1` están subidos a `origin`; `origin/master` sigue en `375fcfd`. Pull request `dev` → `master` en curso (ver «Siguiente paso»).
- `710b4e1` y `d047c5c` no llevan `Co-Authored-By`; no se puede reescribir la historia.
- `top_customers` no tiene contrato propio; su criterio de moneda es una suposición.
- Si cambia el código en fases posteriores: la spec, `analysis.md` y el aviso de `CLAUDE.md` describen defectos de hoy y habrá que actualizarlos.

## Siguiente paso

Cerrar el pull request `dev` → `master` de la fase 1 (la rama de entrega sigue sin decidir). Después, ejecutar `uv run python tasks.py deliver 1` y hacer un commit solo con lo recibido (checklist 2.1).
