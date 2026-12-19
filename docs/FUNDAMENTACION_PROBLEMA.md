# Fundamentación del problema — Águila 2.0 (versión detallada)

> **Equipo 1X100** · Hack 2026 CChC · Track 2: *Agentes para la Obra* · Actualizado el 18 de diciembre de 2026
> Versión corta para el pitch: [PROBLEMA_PITCH.md](PROBLEMA_PITCH.md). Documento de trabajo original: [fuentes/Fundamentacion_problema_Hackathon_CChC.md](fuentes/Fundamentacion_problema_Hackathon_CChC.md).

---

## 1. Alcance acotado

El primer planteamiento de Águila (CCTV, drones, visión continua) y luego Águila 2.0 completo (guía por voz, FFT acústico, VLM, Estado de Pago, índice de recontratación, drones) eran más de lo que se puede demostrar con solidez en un fin de semana. Este documento fija el problema en un caso concreto y deja el resto como evolución.

| | Dentro del alcance (demo del domingo) | Fuera del alcance (roadmap) |
|---|---|---|
| Etapa de obra | Terminaciones y pre-entrega de departamentos | Obra gruesa, fachadas, inspección en altura |
| Recinto | Baño (cerámica, sellos, desagüe) | Cocina, tablero eléctrico, resto de recintos |
| Captura | Foto con control de nitidez y golpe de cerámica grabado en el celular | Verificación semántica con VLM, termografía, drones (DAN 151) |
| Flujo | Hallazgo → responsable → plazo → cierre validado con foto antes/después | Integración con ERP, licitaciones, firma electrónica |
| Decisión | Índice de recontratación como apoyo, con nivel de certeza | Retención automática de Estado de Pago |

El problema que atacamos no es *detectar* defectos (el inspector ya los ve), sino **que cada hallazgo llegue al responsable, se cierre con evidencia y quede en un historial que sirva para decidir**.

## 2. Definición del problema

Durante las terminaciones, el inspector, el jefe de calidad o la ITO detectan defectos: cerámicas huecas, sellos de silicona cortados, pendientes que empozan agua. Hoy esos hallazgos se registran en fotos de WhatsApp, planillas por proyecto o papel. A partir de ahí:

- hay que identificar a mano qué subcontratista ejecutó esa partida y qué dice su contrato;
- el aviso depende de un mensaje informal, sin plazo ni confirmación;
- el cierre rara vez queda respaldado con una foto de la reparación;
- la información no se consolida entre obras.

**Problema central:** *la gestión de hallazgos de terminaciones es tardía y poco trazable, por lo que los defectos llegan a la entrega o a postventa, y las decisiones de recontratación de subcontratistas se toman sin evidencia.*

El desafío es que cada hallazgo sea **oportuno, accionable y trazable**, desde que se detecta hasta que se cierra.

## 3. Evidencia

### 3.1 Evidencia sectorial (respalda el problema general)

- **Comunicación e información como causa de retrabajo (EE. UU.).** Una encuesta a profesionales de la construcción atribuyó el 48 % de los retrabajos a mala comunicación (26 %) y a información deficiente del proyecto (22 %). Es evidencia internacional, no una estimación chilena. [PlanGrid y FMI, *Construction Disconnected* (2018), p. 19](https://www.autodesk.com/blogs/construction/wp-content/uploads/2023/03/Construction_Disconnected.pdf#page=19) · [resumen](https://www.autodesk.com/blogs/construction/construction-disconnected-fmi-report/).
- **Datos de obra en Chile.** La CChC y Matrix Consulting identificaron dificultades de disponibilidad y calidad de los datos de obra, y la necesidad de capturar y estructurar datos operacionales para analizarlos. [CChC, Estudio de productividad (2020), p. 17](https://catalogo.extension.cchc.cl/documentos/documentos/45117-2.pdf#page=17).
- **Productividad.** La Comisión Nacional de Productividad estimó una brecha promedio de 49 puntos porcentuales entre la construcción chilena y países referentes de la OCDE (2000–2018), con oportunidades de mejora en coordinación, supervisión y métodos de trabajo. [CNP, Productividad en el sector de la construcción (2020)](https://cnep.cl/estudios-publicados/sectores-y-areas-transversales/productividad-sector-construccion-2020).

### 3.2 Evidencia específica de terminaciones y postventa

- **Responsabilidad legal.** La Ley General de Urbanismo y Construcciones (art. 18) hace responsable al primer vendedor por fallas o defectos: 10 años para la estructura, 5 años para instalaciones y 3 años para terminaciones. Un defecto de terminación que pasa la entrega sigue siendo un costo de la inmobiliaria. [BCN, Ley Fácil: calidad de la construcción](https://www.bcn.cl/portal/leyfacil/recurso/calidad-de-la-construccion).
- **Estudios de postventa en Chile** (por revisar para extraer cifras): [UNAB, Costos post venta en el mercado inmobiliario](https://repositorio.unab.cl/items/d4ff1aa8-2d1f-4518-9d62-0457ebc9d24b) · [U. de Chile, Soluciones del proceso constructivo para reducir problemas de posventa en viviendas nuevas en la RM](https://repositorio.uchile.cl/handle/2250/206642).

### 3.3 Lo que la evidencia no prueba

- La cifra **"2 %–5 % del costo directo en postventa"** que aparece en el Documento Cero no tiene fuente identificada. Se trata como **estimación del equipo a validar** con el mentor o con los estudios de §3.2, y no se usa en el pitch hasta tener respaldo.
- Los estudios respaldan problemas generales de comunicación, coordinación y datos. **No prueban** que la gestión informal de hallazgos sea la causa principal de la postventa en las obras objetivo, ni cuantifican el impacto de Águila. Eso requiere entrevistas y, después, un piloto.

## 4. Árbol del problema

| Nivel | Descripción |
|---|---|
| Causas (hipótesis) | Hallazgos registrados en WhatsApp, papel o planillas por proyecto; asignación manual del responsable y del contrato; avisos sin plazo ni confirmación; cierre sin evidencia de reparación; información que no se consolida entre obras. |
| **Problema central** | **Gestión tardía y poco trazable de los hallazgos de terminaciones.** |
| Consecuencias | Unidades entregadas con defectos; reclamos de postventa dentro de los plazos legales; retrabajos y visitas repetidas; Estados de Pago aprobados sin cierre real; recontratación de subcontratistas con mal desempeño. |

## 5. Manifestaciones observables

| Situación en obra | Consecuencia |
|---|---|
| Cerámica hueca junto a la tina, reportada por WhatsApp | Se pierde en el chat; aparece meses después como reclamo de postventa. |
| Sello de silicona cortado; no está claro si es de gasfitería o de terminaciones | Discusión sobre el responsable; la reparación se atrasa. |
| Subcontratista dice "ya está reparado" | Sin foto de cierre, el inspector debe volver a revisar o confiar. |
| Estado de Pago del subcontratista con defectos abiertos | Se paga sin evidencia de cierre; se pierde la palanca para exigir la reparación. |
| Nueva licitación en otra obra | Se elige al mismo subcontratista porque nadie tiene su historial. |

**Flujo actual (hipótesis):** detección → foto por WhatsApp → buscar responsable y contrato → aviso informal → reparación → revisión (a veces) → cierre sin registro.
**Flujo con Águila:** detección guiada → hallazgo estructurado con foto → responsable y cláusula asignados automáticamente → aviso con plazo → foto de reparación → validación humana del cierre → historial e índice de recontratación.

## 6. Usuarios

- **Comprador:** Gerencia de Construcción, Operaciones o Calidad de constructoras e inmobiliarias.
- **Usuario primario:** inspector de terreno, jefe de calidad, ITO.
- **Usuario secundario:** subcontratistas (reciben el aviso y suben la foto de cierre); administrador de obra (aprueba Estados de Pago).

## 7. Indicadores para evaluar la solución

| Indicador | Definición | En Águila |
|---|---|---|
| Tiempo de registro | Minutos desde la detección hasta crear el hallazgo. | Medido por la app. |
| Tiempo de derivación | Minutos desde el registro hasta notificar al responsable. | Medido por el backend. |
| Tiempo de cierre | Tiempo desde el registro hasta el cierre validado. | Base del cumplimiento de plazo (SLA). |
| Trazabilidad | % de hallazgos con responsable, cláusula, estado, foto antes/después e historial. | Objetivo: 100 % de los registrados. |
| Aprobación a la primera (FTR) | % de reparaciones aceptadas en la primera revisión. | Entra al índice de recontratación. |
| Reincidencia | Hallazgos repetidos por subcontratista, partida o causa. | Entra al índice de recontratación. |
| Carga administrativa | Tiempo dedicado a registrar y gestionar un hallazgo. | Comparar con la práctica actual en entrevistas. |

Estos indicadores necesitan una línea base. El prototipo puede medir su propio flujo, pero no demostrar ahorros reales sin una comparación en terreno.

## 8. Hipótesis de solución y MVP

Águila es un agente que corre en el celular del inspector. Guía la inspección del recinto según el Manual de Tolerancias CChC, estructura cada hallazgo, propone responsable, cláusula y plazo, y lo deriva tras validación humana. Conserva estado e historial, exige cierre con foto antes/después y resume el desempeño de cada subcontratista en un índice con nivel de certeza según cuántas unidades respaldan el dato.

**Demo del domingo (un flujo completo):** el inspector inspecciona el baño de un departamento y detecta una cerámica hueca → Águila asigna el hallazgo al subcontratista de revestimientos y cita su cláusula → la unidad queda bloqueada para entrega y el subcontratista recibe el aviso con plazo → el subcontratista sube la foto de reparación → el inspector valida el cierre → el tablero muestra el tiempo de cierre y el índice del subcontratista.

**Principios:** la decisión final (cerrar, retener, recontratar) siempre es humana; los datos de demo son simulados y se declaran como tales.

## 9. Preguntas para el mentor

1. En las obras que conoce, ¿qué defectos de terminaciones generan más postventa? ¿El baño es un buen caso para empezar?
2. ¿Puede describir un hallazgo real reciente, desde que se detectó hasta que se cerró? ¿En qué paso se perdió más tiempo?
3. ¿Quién registra hoy los hallazgos, por qué canal, y quién tiene la facultad de exigir la reparación al subcontratista?
4. ¿Se retiene hoy el Estado de Pago por defectos abiertos? ¿Con qué evidencia?
5. ¿Existe algún registro del desempeño de subcontratistas entre obras? ¿Quién decide la recontratación?
6. ¿Tiene alguna cifra o estudio del costo de postventa sobre el costo directo que podamos citar?
7. ¿Qué sistema o procedimiento existente deberíamos complementar en vez de duplicar?
8. Si solo pudiéramos demostrar un flujo, ¿cuál lo convencería de pilotearlo y con qué indicador?

## 10. Validación rápida con usuarios de obra

- ¿Cómo registra hoy un defecto de terminación y cuánto tarda en llegar al subcontratista?
- ¿Cómo comprueba que se reparó?
- ¿Recuerda un defecto que llegó a postventa y que se había visto antes de la entrega? ¿Cuánto costó?

Registrar ejemplos reales, roles y tiempos. Cinco a diez entrevistas exploratorias pueden orientar el alcance, sin pretender representatividad estadística.

## 11. Alineación con los criterios de evaluación

| Criterio | Enfoque |
|---|---|
| Originalidad e impacto | Cerrar el ciclo hallazgo → reparación → pago → recontratación, que hoy está roto entre WhatsApp, planillas y memoria. |
| Profundidad técnica | Agente con protocolos de inspección, cruce contra contratos, estado persistente offline-first y validación humana antes de decisiones relevantes. |
| Valor de uso | Registrar en pocos pasos desde el celular; el responsable ve qué debe reparar y en qué plazo; la gerencia ve el desempeño. |
| Viabilidad | Un flujo completo sin hardware nuevo, sin CCTV y sin entrenar modelos; el backend del flujo ya existe en el repositorio. |
