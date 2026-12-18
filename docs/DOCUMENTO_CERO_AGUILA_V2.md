# Documento Cero — Águila 2.0 (Pivote Oficial Hack 2026 CChC)

> **Equipo:** **1X100** — Felipe Riquelme (Líder · Contacto principal), Alexander Colque, Rodolfo Recabarren  
> **Competencia:** Hack 2026 CChC · Track 2: *Agentes para la Obra*  
> **Repositorio Oficial:** `https://github.com/hack-cchc-2026/1x100`  
> **Fecha del Pivote:** 18 de diciembre de 2026

---

## 1. Por Qué Pivoteamos (Aprendizaje de Terreno)

En la primera versión (cámaras CCTV + drones para seguridad), detectamos junto al mentoring un supuesto frágil: muchas cámaras de obra son perimetrales mirando hacia afuera o de baja resolución para visión computacional continua.

El pivote **Águila 2.0** elimina toda fricción de hardware: usa el único dispositivo que ya está en el **100% de las faenas** —el celular del inspector— y ataca uno de los mayores dolores económicos de las constructoras e inmobiliarias: **retrabajos, postventa y recontratación a ciegas de subcontratistas**.

### 1.1 Alcance acotado (18-12-2026)

La versión completa quedó demasiado grande para demostrarse bien en el hackathon. El problema se fija en **la gestión tardía y poco trazable de los hallazgos de terminaciones**, y la demo se limita a **un flujo completo en un baño**: hallazgo → responsable y cláusula → plazo → cierre con foto antes/después → índice del subcontratista. VLM, retención automática de Estado de Pago, otros recintos y drones pasan al roadmap.

- Problema para el pitch: [PROBLEMA_PITCH.md](PROBLEMA_PITCH.md)
- Fundamentación detallada, evidencia y supuestos: [FUNDAMENTACION_PROBLEMA.md](FUNDAMENTACION_PROBLEMA.md)

---

## 2. Ficha de Producto e Innovación

- **Dolor que resuelve:** los hallazgos de terminaciones mueren en fotos perdidas en WhatsApp y planillas aisladas; las unidades se entregan con fallas ocultas (cerámica hueca, sellos cortados, tableros mal rotulados) que generan postventa cara (la ley hace responsable al vendedor por 3 años en terminaciones; costo sobre el costo directo por validar), y se recontratan subcontratistas deficientes obra tras obra por falta de evidencia auditable.
- **A quién apunta (ICP):** Constructoras e inmobiliarias en Chile en etapa de terminaciones y entrega de edificios/viviendas (Comprador: Gerencia de Operaciones/Construcción/Calidad; Usuario primario: Jefe de Calidad, ITO, Inspector de terreno; Usuario secundario: Subcontratistas).
- **Propuesta de valor:**
  1. **Agente activo en terreno (celular):** guía acciones físicas por voz/pantalla según el **Manual de Tolerancias CChC** (*"golpea las cerámicas junto a la tina"*, *"fotografía el sello de silicona"*, *"prueba el diferencial"*).
  2. **Percepción liviana sin servidor en obra:** control de nitidez/brillo on-device + análisis acústico FFT (golpe en cerámica) en el celular; verificación semántica VLM asincrónica (serverless, centavos por edificio).
  3. **Cruce contractual + Estado de Pago:** cita la cláusula exacta incumplida, bloquea la entrega de la unidad (`BLOCKED_FOR_HANDOVER`), exige foto de cierre *antes/después* y calcula la retención sugerida de Estado de Pago.
  4. **Índice de Recontratación con Certeza (`N`):** fórmula auditable (`0.45 * FTR + 0.30 * SLA + 0.25 * (1 - Reincidencia)`) con nivel de certeza `BAJA` (`N < 5`, sin veto injusto), `MEDIA` (`5..14`) y `ALTA` (`>= 15`). La decisión final siempre es humana.
- **Visión de escalamiento (Fase 2 — Drones DAN 151):** sobre el mismo motor contractual se enchufan vuelos de dron para avance diario/semanal de **obra gruesa** e **inspección exterior final** (fachadas, techumbres, sellos en altura).

---

## 3. Arquitectura Técnica de 2 Capas

1. **Capa 1 — Offline-First (Celular gama media-baja):** guía por voz nativa, validación de nitidez/brillo, DSP acústico FFT sobre audio de 3 s y cola offline. Funciona en subterráneo -3 o piso 24 sin señal.
2. **Capa 2 — Backend Modular FastAPI + SQLite WAL + Outbox:** cruza contratos activos YAML, comprime evidencia JPEG (`< 150 KB`), gestiona notificaciones con TTL anti-ráfaga (`120 s`), bloquea/libera unidades y genera el Acta de Recepción. *(VLM externo desactivado por defecto con `VLM_DRY_RUN=true`.)*

---

## 4. Textos Listos para Copiar en `hack2026.communityos.io` (Ficha de Proyecto)

### Nombre del proyecto
```text
Águila — Copiloto de Inspección de Terminaciones y Control Contractual
```

### Problema
```text
En la etapa de terminaciones, los defectos se detectan pero no se cierran. Cerámicas huecas, sellos de baño cortados o pendientes que empozan agua quedan en fotos de WhatsApp y planillas por proyecto, sin responsable asignado, sin plazo y sin evidencia de reparación. Muchos llegan a la entrega y vuelven como reclamos de postventa, de los que el vendedor responde hasta 3 años por ley.

Como esa evidencia no se consolida, las constructoras vuelven a contratar subcontratistas con mal desempeño obra tras obra. El problema no es detectar: es cerrar y recordar. La evidencia sectorial apunta en la misma dirección: en EE. UU. el 48% de los retrabajos se atribuye a mala comunicación e información deficiente (PlanGrid/FMI 2018), y en Chile la CChC identifica la falta de datos de obra estructurados como barrera de productividad (2020).
```

### Solución
```text
Águila es un agente de IA mobile-first que corre desde el celular del inspector (sin cámaras nuevas ni servidores en obra) y cierra el ciclo completo: terreno -> calidad -> Estado de Pago -> decisión de recontratación.

1. Inspección guiada en terreno: basado en el Manual de Tolerancias CChC, el agente indica acciones físicas por voz y pantalla (golpear cerámicas y analizar 3s de audio con FFT liviano, fotografiar sellos húmedos con control de nitidez on-device, y guiar la prueba física del diferencial del tablero eléctrico). Funciona offline en pisos altos o subterráneos.

2. Cruce contractual y cierre verificado: asigna automáticamente el hallazgo al subcontratista según partida, cita la cláusula exacta incumplida, bloquea la unidad para entrega si es crítica, notifica con plazo SLA y exige foto de cierre (antes/después) para liberar el Estado de Pago.

3. Índice de Recontratación con Certeza (N): calcula un puntaje auditable (aprobación a la primera, cumplimiento SLA y reincidencia) indicando certeza BAJA/MEDIA/ALTA según la cantidad de unidades inspeccionadas, para que el administrador decida con evidencia y sin vetos injustos. En Fase 2 escala con drones (DAN 151) para avance de obra gruesa e inspección de fachadas.
```

### Avance actual
```text
Qué tenemos hecho:
- Pivote completado con validación de mentoring (cero fricción de hardware: 100% operable desde el celular).
- Backend modular FastAPI + SQLite WAL operativo en el repositorio oficial 1X100: protocolos guiados CChC (4 recintos), contratos activos (4 subcontratistas), análisis acústico FFT de cerámica hueca, control de nitidez/brillo de fotos, compresión segura (<150 KB), outbox offline-first con TTL, motor de retención de Estado de Pago, Scorecard de Recontratación con nivel de certeza N y Acta de Recepción.
- Suite de pruebas automatizadas en verde verificando acústica, calidad de foto, contratos, scoring y corte vertical completo.

Qué nos falta por completar:
- Interfaz web mobile-first (PWA React) conectada al backend para demostración en vivo desde el celular (guía por voz, captura de audio/foto, dashboard gerencial y Scorecard).
- Integración opcional con API VLM serverless bajo autorización y ensayo de pitch con demo en vivo.
```
