# Checklist de la práctica de Kivora

Fuente: `assignment.md`. Ruta con OpenSpec 1.17.0.
Marca un punto solo cuando exista evidencia y anótala al lado.

## Reglas permanentes
- [ ] R1. La interfaz `python -m kivora --inbox --reference --out` no cambia
- [ ] R2. Nada ajustado a los datos de ejemplo: funciona con otros valores y otras fechas
- [ ] R3. `data/inbox/` y `deliveries/` sin modificar
- [ ] R4. Commits reales y frecuentes, con `Co-Authored-By` en los del agente y sin reescribir la historia
- [ ] R5. Tags `phase-1` a `phase-6`, en orden, sobre el último commit de cada fase
- [ ] R6. Ambigüedades detectadas, decididas, justificadas y documentadas
- [ ] R7. Entregables en las rutas fijas
- [ ] R8. Sin secretos en el repositorio

## Fase 1. Entender antes de tocar (KIV-100)
- [x] 1.1 Repositorio analizado en modo plan — sesión en modo plan hasta aprobar el plan; el plan está fuera del repo (`~/.claude/plans/`), sin rastro en el historial
- [x] 1.2 `docs/analysis.md`: cada afirmación con archivo y línea, o comando y resultado — 27 citas `archivo:línea` comprobadas con un script, todas válidas; comandos `uv run` con resultado
- [x] 1.3 El análisis responde a las cuatro preguntas del ticket — secciones 1 a 4 de `docs/analysis.md`
- [x] 1.4 `CLAUDE.md` corto y verificado: qué es, cómo se ejecuta y prueba, qué no se toca, cuándo algo está terminado — 33 líneas; se ejecutaron `tasks.py test` y `check` y `python -m kivora` con `uv run`
- [x] 1.5 Sección Respuesta de `docs/tickets/KIV-100.md` — `docs/tickets/KIV-100.md:37` en adelante
- [x] 1.6 `openspec init` ejecutado y `openspec/config.yaml` completado con el contexto del proyecto — commit `710b4e1` (init) y `dd35657` (config)
- [x] 1.7 `openspec/specs/daily-sales/spec.md`: cómo funciona hoy `daily_sales`, defectos incluidos — commit `dd35657`, 11 requisitos
- [x] 1.8 `openspec validate --all --strict` pasa — `✓ spec/daily-sales`, 1 passed, 0 failed, salida 0
- [x] 1.9 Sin cambios en `kivora/`, `sql/` ni `tests/` — `git diff --stat 375fcfd HEAD -- kivora sql tests` vacío
- [ ] 1.10 Tag `phase-1`

## Fase 2. Especificar y planificar (KIV-101)
- [ ] 2.1 `tasks.py deliver 1` y commit solo con lo recibido
- [ ] 2.2 `/opsx:propose add-customer-metrics`, con objetivo y fuera de alcance
- [ ] 2.3 Requisitos numerados en los deltas de `specs/`
- [ ] 2.4 Escenarios en los deltas de `specs/`, con datos y cifras reales de `data/inbox/`
- [ ] 2.5 Aclaraciones en `design.md`: ambigüedad, opciones, decisión y motivo
- [ ] 2.6 Commit del change completo tal como lo generó el agente
- [ ] 2.7 Change revisado (`/opsx:update` o a mano) en otro commit, y tabla de lo que cambiaste en `docs/report.md`
- [ ] 2.8 Cada tarea de `tasks.md` dice cómo se verifica
- [ ] 2.9 Sesión exportada con `/export` en `docs/sessions/`, sin editar
- [ ] 2.10 `openspec validate add-customer-metrics --strict` pasa
- [ ] 2.11 El delta de cada capacidad nueva tiene un `## Purpose` real (si falta, la validación estricta falla después de archivar)
- [ ] 2.12 Sin cambios en `kivora/`, `sql/` ni `tests/`
- [ ] 2.13 Tag `phase-2`

## Fase 3. Preparar al agente
- [ ] 3.1 `.claude/settings.json`: qué se permite, qué se pregunta y qué se prohíbe
- [ ] 3.2 Al menos un mecanismo de extensión propio (los de OpenSpec no cuentan), probado y que se ejecuta sin errores
- [ ] 3.3 `docs/report.md`, sección Configuración del agente: tabla de protecciones (riesgo, mecanismo, tipo y por qué ese tipo)
- [ ] 3.4 Cada mecanismo justificado: problema, por qué ese y qué aporta frente a pedirlo directamente
- [ ] 3.5 Tag `phase-3`

## Fase 4. Implementar con un bucle de feedback (KIV-101)
- [ ] 4.1 Tarea `acceptance` en `tasks.py`: comprueba los escenarios de la spec y sale con 0 solo si todos pasan
- [ ] 4.2 `daily_customer_metrics.csv` con las columnas del ticket: `metric_date`, `customer_id`, `country`, `orders_count`, `gross_amount`, `refunded_amount`, `net_amount`, `refunds_count`, `last_purchase_date`
- [ ] 4.3 `rejected.csv` con `source`, `record_id` y `reason`
- [ ] 4.4 `quality_report.json` con el formato del ticket y al menos dos controles
- [ ] 4.5 Test: eliminación correcta de duplicados
- [ ] 4.6 Test: valores nulos
- [ ] 4.7 Test: devoluciones parciales
- [ ] 4.8 Test: varias devoluciones sobre un mismo pedido
- [ ] 4.9 Test: devoluciones sin pedido asociado
- [ ] 4.10 Test: importe neto
- [ ] 4.11 Test: sin duplicidades después de los joins
- [ ] 4.12 Cada test falla con el código roto
- [ ] 4.13 Tests existentes que contradicen el contrato: decisión justificada
- [ ] 4.14 Dos ejecuciones dan ficheros idénticos
- [ ] 4.15 Cada vuelta del ciclo registrada en `docs/report.md`
- [ ] 4.16 Respuesta a Finanzas en `docs/tickets/KIV-101.md`, en lenguaje de negocio
- [ ] 4.17 Sesión exportada en `docs/sessions/`
- [ ] 4.18 Implementado con `/opsx:apply`, con commits que citan las tareas
- [ ] 4.19 `/opsx:archive` antes del tag y `openspec validate --all --strict` en verde
- [ ] 4.20 `tests` y `acceptance` en verde y tag `phase-4`

## Fase 5. Gestionar un cambio (KIV-102)
- [ ] 5.1 `tasks.py deliver 2` y commit solo con lo recibido
- [ ] 5.2 `/opsx:propose support-refunds-v2`, con el análisis en la sección `Impact` de `proposal.md` y en su propio commit antes del código
- [ ] 5.3 Deltas de `specs/` (solo lo que cambia) y `tasks.md`
- [ ] 5.4 Tests que fallan con el código anterior y pasan con el nuevo
- [ ] 5.5 Sin regresiones: todo lo de la fase 4 sigue en verde
- [ ] 5.6 Respuesta en `docs/tickets/KIV-102.md`
- [ ] 5.7 Sesión exportada en `docs/sessions/`
- [ ] 5.8 `/opsx:apply` y `/opsx:archive` antes del tag
- [ ] 5.9 Tag `phase-5`

## Fase 6. Revisar y cerrar
- [ ] 6.1 Revisión con un revisor distinto de la sesión que escribió el código
- [ ] 6.2 `docs/review.md`: hallazgo, quién lo encontró, gravedad, decisión y motivo
- [ ] 6.3 Cambios aceptados aplicados
- [ ] 6.4 `README.md`: qué produce, cómo se ejecuta, cómo se prueba y cómo se trabaja con el agente
- [ ] 6.5 `docs/report.md` con las siete secciones del apartado 6 del enunciado
- [ ] 6.6 Al menos tres sesiones en `docs/sessions/` (fases 2, 4 y 5), sin secretos ni datos personales
- [ ] 6.7 `openspec validate --all --strict` pasa y no queda ningún change sin archivar
- [ ] 6.8 Uso de OpenSpec justificado en la memoria
- [ ] 6.9 Tag `phase-6`

## Entrega
- [ ] E1. Repositorio privado llamado `kivora-pipeline`
- [ ] E2. Profesor añadido como colaborador
- [ ] E3. Rama `main` y tags subidos: `git push origin main --tags`
- [ ] E4. Archivo con la URL subido al campus