# Guardas de evidencia visual y conformidad

## Tres decisiones distintas

1. Calidad técnica: resolución mínima de la escala de análisis (320 × 240), nitidez en escala de 640 px, exposición global y recortes extremos, desenfoque direccional. Cliente evalúa el JPEG que enviará; servidor recalcula. Los límites son heurísticos iniciales, no garantía de visibilidad; calibrarlos con las cámaras reales.
2. Validez semántica: si está habilitado el modelo multimodal, recibe los píxeles (JPEG sin EXIF), el paso y exclusivamente las reglas del catálogo local asociadas y aplicables al paso. El modelo devuelve `NOT_EVALUABLE`, `POSSIBLE_FINDING` o `VISIBLE_NO_FINDING`, con explicación e IDs de reglas. Fallo de conexión, ausencia de reglas o configuración y referencias inexistentes => no evaluable. No evalúa mediciones, defectos ocultos, certificaciones ni reglas no suministradas.
3. Conformidad: decisión personal del inspector, con evidencia técnica, mediciones aplicables sin pendientes/contradicciones, catálogo disponible y, si está habilitado, resultado semántico sin hallazgo visible. No es certificación normativa: las reglas de referencia continúan en borrador. La captura y la cola siguen disponibles offline; la interfaz evita contabilizar una conformidad hasta que el servidor valide.

Los resultados se conservan en la indicación del intento y en la respuesta de evaluación (`visual_assessment`, `conformity_blockers`). Un hallazgo humano no se elimina por una foto deficiente; debe permanecer pendiente de evidencia. La revisión de cierre sigue requiriendo decisión humana autorizada.

## Habilitación

Por defecto sigue `VLM_DRY_RUN=true`: no sale ninguna foto al nodo remoto; es una inspección manual asistida, no una evaluación visual IA. Para la demo con visión, el equipo debe autorizar el envío de imágenes a su nodo de inferencia y elegir un modelo multimodal compatible:

```dotenv
VLM_DRY_RUN=false
AGUILA_INFERENCE_URL=<URL del nodo autorizado>
AGUILA_INFERENCE_TOKEN=<token del nodo, si corresponde>
AGUILA_VLM_MODEL=<modelo multimodal instalado que acepta imágenes>
```

Reiniciar backend y nodo actualizado (`scripts/inference_node.py`). Comprobar `/api/v1/health`: `VISUAL_REMOTE_CONFIGURED` significa configuración, no que el modelo haya sido probado. Nunca presentar el modo manual como análisis con IA. No elegir proveedor ni modelo implícitamente. Usar datos ficticios y entorno autorizado para la prueba.

## Prueba de aceptación en la obra

| Caso | Resultado exigido |
|---|---|
| Foto borrosa, oscura, muy pequeña | Pendiente, solicitar repetir. |
| Foto nítida de objeto ajeno o encuadre incompleto | Modelo debe abstenerse; la salida no evaluable bloquea conformidad. |
| Medición faltante, fuera de rango, sin cotejo | Pendiente o hallazgo, nunca conforme. |
| Modelo sin conexión o sin reglas aplicables | Pendiente; no hay aprobación automática. |
| Foto pertinente, datos válidos y confirmación humana | Conformidad personal del inspector, no certificación. |
| Cierre con foto rechazada | Reintento permitido, hallazgo no cerrado automáticamente. |

Pruebas locales: `python -m pytest` y desde frontend `node --test photoCheck.test.mjs normativeCheck.test.mjs`. Pruebas de integración semántica usan respuestas simuladas; validar el modelo real con fotos buenas, malas, irrelevantes y límites antes del pitch. No se alteraron ni validaron nuevas reglas jurídicas.
