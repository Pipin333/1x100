# Agente de soluciones y planificación

Estado: **MVP para la demo**, con un hallazgo de punta a punta (palmeta hueca del baño) y opciones genéricas para los demás. Todas las cifras son **estimados de referencia con datos de ejemplo**: no son cotización ni programación contractual.

## Qué agrega

Hasta ahora Águila detecta el problema y avisa. Este componente le da el paso agéntico siguiente:

1. La inspección (o el cruce normativo) registra un hallazgo **no cumple**.
2. El agente **propone 2 o 3 soluciones**, cada una con costo total, horas de trabajo, término estimado y si entra en el plazo contractual de corrección (SLA del contrato). Recomienda una y explica por qué.
3. **Una persona elige** (encargado de obra o jefe de calidad). El agente nunca elige solo.
4. El agente **desarrolla la opción elegida** en tres partes:
   - **Recursos:** humanos (rol, cantidad, horas), técnicos (materiales y equipos) e infraestructura y logística.
   - **Presupuesto:** partidas, costo directo, gastos generales, contingencia, total, y a cargo de quién va según el contrato.
   - **Programación:** tareas con dependencias, en la jornada de la obra; los curados corren como espera en horas corridas. Compara el término con el plazo contractual y alerta si no alcanza (pedir ampliación o cambiar de opción).

Elegir un plan **no cierra el hallazgo ni libera la unidad**: el cierre sigue siendo la decisión humana con foto antes/después.

## Cómo está hecho

| Pieza | Archivo |
|---|---|
| Playbooks (opciones, recursos, tareas, precios de ejemplo) | `config/remediation_playbooks.yaml` |
| Planificador determinista (opciones, presupuesto, calendario, SLA) | `aguila/domain/remediation.py` |
| Servicio del agente (textos opcionales por modelo) | `aguila/backend/remediation_agent.py` |
| Pantalla en la bandeja del encargado | `frontend/src/components/RemediationPanel.tsx` |
| Pruebas | `tests/test_remediation_agent.py` |

API:

- `GET /api/v1/observations/{id}/remediation/options` → propuesta (no decide).
- `POST /api/v1/observations/{id}/remediation/plan` → registra la elección humana (solo `SITE_MANAGER` o `QUALITY_LEAD`) y devuelve el plan. Se guarda en la observación (`remediation_decision`).
- `GET /api/v1/observations/{id}/remediation/plan` → plan guardado.

**Modelo:** el proveedor sigue pendiente de decisión del equipo. El agente reutiliza la integración del copiloto (`AGUILA_INFERENCE_URL`, `AGUILA_LLM_MODEL`, por defecto Gemma en el PC auxiliar). Sin modelo, o si responde mal, funciona en modo determinista y sin red. El modelo solo redacta la justificación de cada opción y el resumen del plan; los textos con montos se descartan. **Cifras, recomendación y elección nunca dependen del modelo.**

**Cobertura:** playbooks detallados para `CERAMICA_ADHERENCIA` (3 opciones: reposición puntual, inyección de resina, recambio del paño), `SELLO_SILICONA_TINA` (2) y `BANO_ACCESIBLE` (2, barra de apoyo fuera de medida; se activa cuando entre el cruce normativo del PR 21). Cualquier otro paso recibe 2 opciones genéricas desde su `remediation_template` (reparación según protocolo o visita de especialista), marcadas como plantilla.

En el ensayo local, `python scripts/demo_bano.py` simula el hallazgo del DEPTO-302 el 2 de noviembre de 2027 a las 09:00 de Chile. La reposición termina el día 4 a las 08:30 y el plazo contractual vence a las 09:00. La aplicación y el ensayo contra una URL conservan la hora real.

El cruce con la carta Gantt exige una de las 12 unidades configuradas. La actividad 4.3.5 tiene cero días de holgura. Para estimar su riesgo contamos las jornadas de lunes a viernes que toca la reparación, sin descontar feriados. Si empieza fuera del periodo de la actividad, se muestra el contexto histórico y se dejan sin estimar el atraso y el encaje en la holgura. Esta comparación es independiente del calendario del planificador y del plazo contractual.

**Días hábiles en la demo:** en modo desarrollo (`AGUILA_ENV=development`) todos los días cuentan como hábiles con el horario del lunes, para que un hallazgo registrado en fin de semana se programe igual que uno de día hábil. Se desactiva con `AGUILA_DEMO_DIAS_HABILES=false`. En un despliegue real rige la jornada del YAML (lunes a viernes 8–17, sábado 8–13) y el plan indica `calendario: JORNADA_OBRA`.

## Contexto de obra: Gantt y presupuesto de la Hack 2026 CChC

La obra de la demo es el **proyecto B del paquete de documentos de la organización** (Condominio Parque Los Boldos, 12 departamentos, 3 pisos; **ficticio**). `scripts/importar_obra_hackathon.py` lee los Excel originales (presupuesto y carta Gantt) y genera `config/obra_demo.yaml` con lo justo: partidas de terminaciones con precio unitario, actividades de terminaciones por piso (holgura, ruta crítica, avance real vs plan a la fecha de corte) e hitos de recepción. Los Excel no se suben al repo.

Para un hallazgo en una unidad `DEPTO-<piso><nn>`, la propuesta y el plan traen `contexto_obra`:

- actividad del Gantt que cubre ese recinto (p. ej. `4.3.5 Pisos, quincallería y aseo piso 3`: ruta crítica, holgura 0, 56% real vs 70% plan al 29-10-2027) y el hito siguiente (recepción interna 5-11-2027);
- partida del presupuesto afectada y su precio unitario del contrato (4.4 porcelanato: 1,365 UF/m² ≈ $55.965/m²);
- por opción: días que ocupa el recinto, si cabe en la holgura y el atraso potencial; y lo que vale esa superficie a precio de contrato.

Si la opción recomendada no cabe en la holgura, el motivo lo advierte y nombra la opción que ocupa menos días. **No cambia la recomendación ni elige**: la persona decide entre plazo de obra y solución técnica. El impacto es una estimación de referencia (no reprograma el Gantt). Unidades fuera de la obra (p. ej. `DEPTO-402`) siguen funcionando sin contexto. Archivo: `aguila/domain/obra_contexto.py`; variable `AGUILA_OBRA_PATH`.

El material de pitch de la misma obra (ficha, Gantt, presupuesto por capítulo y generador de documentos) está en el PR #32 (`docs/pitch/aguila/`); el generador acepta la propuesta y el plan de esta API, y los campos nuevos no lo rompen.

## Roadmap (visión completa)

1. **Más hallazgos con playbooks propios:** pendiente de desagüe, cubierta de cocina, diferencial y rotulación (con seguridad RIC), carpinterías y pintura. Cada playbook validado por un profesional, igual que las reglas normativas (borrador → validada).
2. **Precios y rendimientos reales:** conectar a listas de precios de la constructora o del subcontratista y a rendimientos históricos de la obra, con fecha y fuente de cada precio. Reemplazar los datos de ejemplo.
3. **Recursos con disponibilidad real:** cuadrillas, maestros y equipos asignados a otras faenas; el agente detecta choques y propone otra fecha o cuadrilla.
4. **Programación de varios hallazgos a la vez:** agrupar reparaciones por departamento y especialidad para una sola visita, y priorizar por unidades bloqueadas para la entrega.
5. **Plan como orden de trabajo al subcontratista:** enviar el plan elegido como instrucción formal (con cláusula y plazo), recibir su aceptación o contrapropuesta y seguir el avance.
6. **Vínculo con Estado de Pago:** si el plan no se cumple en plazo, proponer la retención según la cláusula, siempre con aprobación humana.
7. **Aprendizaje de la obra:** registrar qué opción se eligió, cuánto costó y cuánto demoró de verdad, para mejorar la recomendación y el índice de recontratación.
8. **Normativa en las opciones:** cuando el hallazgo venga del cruce normativo, citar la regla y exigir que la solución deje la medida dentro del límite antes de proponer el cierre.
