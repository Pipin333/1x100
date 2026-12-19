# Documento Cero — Águila 2.0 (Pivote Oficial Hack 2026 CChC)

> **Equipo:** **1X100** — Felipe Riquelme (Líder · Contacto principal), Alexander Colque, Rodolfo Recabarren  
> **Competencia:** Hack 2026 CChC · Track 2: *Agentes para la Obra*  
> **Repositorio Oficial:** `https://github.com/hack-cchc-2026/1x100`  
> **Actualización:** 18 de diciembre de 2026 (respaldado por investigación empírica en `.scratch/research/PUNTOS_CIEGOS_OBRA_CHILE.md`)

---

## 1. Por Qué Pivoteamos (Aprendizaje de Terreno)

En la primera versión (cámaras CCTV + drones para seguridad), detectamos junto al mentoring un supuesto frágil: muchas cámaras de obra son perimetrales mirando hacia afuera o de baja resolución para visión computacional continua.

El pivote **Águila 2.0** elimina toda fricción de hardware: usa el único dispositivo que ya está en el **100% de las faenas** —el celular del inspector— y se enfoca en el **eslabón roto** entre terreno, calidad, Estados de Pago y recontratación de subcontratistas.

### 1.1 Alcance acotado (18-12-2026)

La versión completa quedó demasiado grande para demostrarse bien en el hackathon. El problema se fija en **la gestión tardía y poco trazable de los hallazgos de terminaciones**, y la demo se limita a **un flujo completo en un baño**: hallazgo → responsable y cláusula → plazo → cierre con foto antes/después → índice del subcontratista. VLM, retención automática de Estado de Pago, otros recintos y drones pasan al roadmap.

- Problema para el pitch: [PROBLEMA_PITCH.md](PROBLEMA_PITCH.md)
- Fundamentación detallada, evidencia y supuestos: [FUNDAMENTACION_PROBLEMA.md](FUNDAMENTACION_PROBLEMA.md)

---

## 2. Evidencia Empírica de la Obra Chilena (Datos Verificados)

| Dimensión | Dato Verificado | Fuente |
| :--- | :--- | :--- |
| **Retrabajos en terminaciones** | **22% de las partidas controladas** en terminaciones en edificación en altura requieren retrabajo (vs. ~10% en obra gruesa). En proyectos medidos, ~13% incurrió en sobrecostos directos de **5% a 10%** del presupuesto; en Chile el retrabajo suele quedar como **“costo oculto”**. | Matrix Consulting / CChC + CNP (2020), Construye2025 |
| **Postventa en proyectos inmobiliarios** | **90%–91%** de los proyectos presentan fallas críticas en los primeros 3 años; **80%–82%** de los requerimientos explotan en los **primeros 12 meses** y **60%** en departamentos requiere reparación física. Top 5 partidas: (1) pisos/cerámicas, (2) puertas de abatir, (3) ventanas/sellos, (4) muros/tabiquería/pintura, (5) cielos falsos. | PlanOK Chile (2025–2026), Construye2025 |
| **Subcontratación en especialidades** | Promedio **36%** en edificación en Chile (vs. 69% OCDE), subiendo a **50%–70%** en terminaciones e instalaciones. | Matrix Consulting / CChC / CNP (2020) |
| **Rotación laboral (amnesia entre obras)** | **~50% de rotación laboral anual** en construcción en Chile (vs. 30%–35% promedio nacional), borrando la memoria institucional entre obras sobre qué subcontratistas fallan. | INE / registros sectoriales |
| **Brecha digital en terreno** | **33%–41%** de constructoras chilenas (y **~68%** en PyMEs) son principiantes digitales. **85%** planifica en Excel y **76%** gestiona costos en hojas de cálculo; subterráneos sin señal exigen operación *offline-first*. | CChC / CDT / BID / Matrix Consulting (2020) |
| **Marco legal — Art. 18 LGUC** | Ley Nº 20.016 fija responsabilidad estricta: **3 años** terminaciones (desde inscripción CBR), **5 años** instalaciones/elementos constructivos (desde Recepción DOM) y **10 años** estructura (desde DOM), con **derecho a repetir** contra subcontratistas. | BCN / Leyes de Chile |
| **Estándar técnico — Manual CDT** | **Manual de Tolerancias para Edificaciones, 3ª Edición (mayo 2018, Doc. Técnico Nº 42)**: **tolerancia 0** para cerámicas sopladas/con oquedad; criterios estrictos para sellos, pinturas y alineamientos. | CDT / CChC |

*(Referencia adicional de `origin/main` en [FUNDAMENTACION_PROBLEMA.md](FUNDAMENTACION_PROBLEMA.md): en EE. UU. el 48% de los retrabajos se atribuye a mala comunicación e información deficiente, PlanGrid/FMI 2018. Nota de rigor: no existe encuesta pública 2024–2026 con un % único de “costo directo perdido en no-calidad” ni de “% exacto de obras que usan WhatsApp” o “malos subcontratistas recontratados”.)*

---

## 3. Posicionamiento Competitivo Honesto (Complementario, No Reemplazo)

**Águila 2.0 NO busca reemplazar a iConstruye, Calidad Cloud ni Foco en Obra.** Se posiciona como la **capa inteligente de terreno *offline-first* que alimenta a iConstruye / ERP**:

| Actor en Chile | Qué SÍ cubre bien hoy | Brecha real que resuelve Águila 2.0 |
| :--- | :--- | :--- |
| **Calidad Cloud** *(líder chileno)* | App móvil offline, pines planos/BIM, checklists, R0/R1/RF, no conformidades y postventa. | Checklist/formulario pasivo: sin copiloto activo por voz paso a paso, sin análisis acústico/multimodal ni scorecard estadístico con certeza `N`. |
| **Foco en Obra** *(incumbente chileno)* | Amarra protocolos de calidad al Estado de Pago, retenciones (5%–10%) y control laboral F30-1. | Flujo de campo basado en formularios manuales; sin guía por voz/acústica FFT ni cruce automático por cláusula específica de multa ni certeza `N`. |
| **iConstruye** *(estándar CChC)* | Portal de Subcontratos y Estados de Pago + módulo de evaluación de proveedores. | Evaluación manual/subjetiva desconectada de la evidencia partida por partida en terreno. **Águila 2.0 alimenta/exporta hacia iConstruye.** |
| **PlanRadar** | Pines en planos, notas de voz pasivas y búsqueda IA sobre registros históricos. | Dictado pasivo; no guía activamente protocolos CDT ni calcula retenciones contractuales ni certeza `N`. |
| **Procore** | Retenciones (`Project Financials`), precalificación e IA *enterprise* de oficina técnica. | Precio/complejidad fuera de medianas/PyMEs chilenas; sin criterios CDT/LGUC ni diagnóstico acústico en terminaciones. |
| **PlanOK** | Fuerte en postventa *después* de la entrega al propietario. | Actúa cuando el subcontratista ya cobró; Águila 2.0 intercepta fallas **antes** de liberar el Estado de Pago. |

---

## 4. Ficha de Producto e Innovación

- **Dolor en 3 fugas (no solo “WhatsApp y Excel”):**
  1. **Inspección desigual en terreno:** detectar una falla depende del ojo, experiencia y rotación del inspector; llenar formularios en terreno genera alta fricción.
  2. **Calidad desconectada de la cláusula contractual:** los defectos no se atan automáticamente a la cláusula incumplida antes de liberar la unidad.
  3. **Amnesia entre obras (~50% rotación anual INE):** sin evidencia auditable consolidada, Compras decide recontrataciones con evaluaciones subjetivas de fin de obra.
- **Cliente Objetivo (ICP):** Constructoras medianas/grandes e inmobiliarias en Chile en etapa de terminaciones y entrega (Comprador: Gerencia de Operaciones/Construcción/Calidad; Usuario primario: Jefe de Calidad, ITO, Inspector; Usuario secundario: Subcontratistas).
- **Separación legal y tributaria en Estados de Pago (crítico en Chile):**
  - La retención sugerida por Águila 2.0 corresponde exclusivamente a la **retención de garantía técnica contractual (5%–10%) y descuentos/multas por calidad**.
  - **No se confunde ni duplica** con la **retención laboral de la Ley Nº 20.123** (certificados **F30 / F30-1** de la Dirección del Trabajo).
  - Respeta la regla tributaria **SII**: la factura se emite por el **avance bruto aprobado + IVA**; la retención técnica se descuenta del **flujo líquido a pagar**, sin rebajar la base imponible de IVA.
- **Índice de Recontratación con Certeza (`N`):** fórmula auditable (`0.45 * FTR + 0.30 * SLA + 0.25 * (1 - Reincidencia)`) con certeza `BAJA` (`N < 5`, sin veto injusto), `MEDIA` (`5..14`) y `ALTA` (`>= 15`). La decisión final siempre es humana y entrega respaldo probatorio para el **derecho a repetir (Art. 18 LGUC)**.
- **Visión Fase 2 (Drones — DGAC DAN 151):** sobre el mismo motor contractual se enchufan vuelos periódicos para avance diario/semanal de **obra gruesa** e **inspección exterior final** (fachadas, techumbres, sellos en altura).

---

## 5. Arquitectura Técnica de 2 Capas (Sin Servidor Central en Obra)

1. **Capa 1 — Offline-First (Celular gama media-baja):** guía por voz nativa (`Web Speech API`), validación de nitidez/brillo on-device (Laplaciano 2D), análisis acústico FFT de 3 s sobre golpe en cerámica y cola offline. Funciona en subterráneo -3 o piso 24 sin señal.
2. **Capa 2 — Backend Modular FastAPI + SQLite WAL + Outbox:** cruza contratos activos YAML, comprime evidencia JPEG (`< 150 KB`), gestiona notificaciones con TTL anti-ráfaga (`120 s`), bloquea/libera unidades y genera el Acta de Recepción exportable a iConstruye/ERP. *(VLM externo desactivado por defecto con `VLM_DRY_RUN=true`.)*

---

## 6. Textos Listos para Copiar en `hack2026.communityos.io` (Ficha de Proyecto)

### Nombre del proyecto
```text
Águila — Copiloto de Inspección de Terminaciones y Control Contractual
```

### Problema
```text
En la etapa de terminaciones en Chile, el problema no es solo detectar fallas: es cerrar y recordar. El 22% de las partidas controladas en terminaciones requiere retrabajo (Matrix/CChC 2020), donde la subcontratación alcanza 50%-70%. Esos defectos quedan en WhatsApp y planillas por proyecto, sin responsable, plazo ni evidencia de reparación, y explotan tras la entrega: el 90%-91% de los proyectos inmobiliarios registra fallas críticas en 3 años y el 80%-82% de los reclamos ocurre en los primeros 12 meses (PlanOK Chile).

Existen 3 fugas abiertas incluso frente a apps como Calidad Cloud, Foco en Obra o iConstruye: (1) inspección desigual y lenta en terreno (33%-41% principiantes digitales; 85% usa Excel en planificación); (2) calidad desconectada de la cláusula específica antes de pagar; y (3) amnesia entre obras agravada por ~50% de rotación anual (INE), que debilita licitaciones y el derecho a repetir bajo el Art. 18 LGUC (3 años terminaciones, 5 instalaciones, 10 estructura). Afecta a Gerencias de Construcción, Jefes de Calidad, ITO, Postventa y Compras.
```

### Solución
```text
Águila no reemplaza a iConstruye, Calidad Cloud ni Foco en Obra: es la capa inteligente de terreno offline-first que los alimenta desde el celular del inspector, sin cámaras nuevas ni servidor en obra.

1. Copiloto guiado en terreno (offline-first): basado en el Manual de Tolerancias CDT/CChC (3a ed. 2018, tolerancia 0 en cerámica soplada), dicta acciones físicas por voz y pantalla (golpear cerámicas y analizar 3s de audio con FFT liviano on-device, fotografiar sellos húmedos con control automático de nitidez/brillo, y guiar la prueba física del diferencial del tablero). Funciona sin señal en pisos altos o subterráneos.

2. Cruce contractual y retención técnica: asigna el hallazgo al subcontratista según partida, cita la cláusula exacta incumplida, bloquea la entrega si es crítica, exige foto antes/después y sugiere la retención técnica contractual (5%-10% sobre el flujo líquido, separada del F30-1 Ley 20.123 y sin rebajar base IVA según SII) exportable a iConstruye/ERP.

3. Scorecard de Recontratación con Certeza (N): reemplaza evaluaciones subjetivas de fin de obra por un puntaje auditable (FTR, SLA y reincidencia) con certeza BAJA/MEDIA/ALTA según muestra N. En Fase 2 suma drones (DAN 151) para avance de obra gruesa y fachadas.
```

### Avance actual
```text
Qué tenemos hecho (viernes 18 — publicado en github.com/hack-cchc-2026/1x100):
- Pivote validado con mentoring hacia 0% fricción de hardware (100% operable desde celular gama media-baja) e investigación empírica chilena (CChC/CDT/Matrix/PlanOK/INE/LGUC Art. 18) con análisis honesto de incumbentes (Calidad Cloud, Foco en Obra, iConstruye).
- Backend modular FastAPI + SQLite WAL operativo: protocolos guiados CDT (4 recintos), contratos activos (4 subcontratistas), análisis acústico FFT de cerámica hueca, control de nitidez/brillo de fotos, compresión segura (<150 KB), outbox offline-first con TTL, bloqueo/liberación de unidades, retención técnica sugerida, Scorecard de Recontratación con certeza N y Acta de Recepción.
- Suite automatizada de 7 pruebas en verde verificando el corte vertical completo.

Qué nos falta por completar:
- Interfaz web mobile-first (PWA React) conectada a la API para demo en vivo desde el celular (voz guiada, captura audio/foto, cierre antes/después y Scorecard gerencial).
- Conexión opcional con VLM serverless bajo autorización y ensayos de pitch + demo en vivo.
```
