# Fundamentación del problema — Águila 2.0 (versión detallada)

> **Equipo 1X100** · Hack 2026 CChC · Track 2: *Agentes para la Obra* · Actualizado el 19 de diciembre de 2026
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

Durante las terminaciones, el inspector, el jefe de calidad o la ITO detectan defectos: cerámicas huecas, sellos de silicona cortados, pendientes que empozan agua. En el perfil objetivo, la hipótesis inicial del equipo es que los hallazgos se registran en fotos de WhatsApp, planillas por proyecto o papel. Cuando el proceso está fragmentado:

- hay que identificar a mano qué subcontratista ejecutó esa partida y qué dice su contrato;
- el aviso depende de un mensaje informal, sin plazo ni confirmación;
- el cierre rara vez queda respaldado con una foto de la reparación;
- la información no se consolida entre obras.

**Problema central:** *En las constructoras medianas de edificación residencial en altura, la gestión tardía y poco trazable de hallazgos de terminaciones dificulta al jefe de obra coordinar y verificar correcciones antes de la entrega, elevando el riesgo de retrabajo, atraso y postventa. La pérdida de historial también puede debilitar futuras decisiones sobre subcontratos.*

El desafío es que cada hallazgo sea **oportuno, accionable y trazable**, desde que se detecta hasta que se cierra.

### 2.1 Segmento inicial y tamaño del mercado

**Cliente objetivo:** constructoras medianas chilenas dedicadas a edificación residencial en altura, con subcontratos de terminaciones, un inspector o equipo de calidad y un encargado de obra responsable de coordinar correcciones antes de la preentrega. La fase inicial es el baño de un departamento en un proyecto con unidades repetitivas. No se incluyen minería, infraestructura vial, obra gruesa ni todo el mercado inmobiliario.

La mediana empresa se define por ventas anuales superiores a 25.000 UF y hasta 100.000 UF. La elección frente a pequeñas y grandes es una **hipótesis comercial**: suficiente coordinación y volumen de inspección para generar valor, con una implantación potencialmente más sencilla que en organizaciones que ya exigen integraciones corporativas. No se ha probado una mayor incidencia de fallas según tamaño de empresa.

**Tamaño verificable en Chile (SII, año comercial 2025):**

| Tramo, actividad 410010 | Empresas | Ventas anuales (UF) | Trabajadores dependientes informados |
|---|---:|---:|---:|
| Micro | 5.023 | 2.988.662,15 | 5.363 |
| Pequeña | 2.325 | 19.211.992,34 | 28.606 |
| **Mediana** | **494** | **24.803.345,22** | **31.819** |
| Grande | 388 | 226.675.303,51 | 220.122 |
| Total con ventas | 8.230 | 273.679.303,22 | 285.910 |
| Sin ventas/sin información | 3.887 | 0 | 821 |

Evolución de medianas residenciales:

| Año | Empresas | Ventas anuales (UF) | Trabajadores dependientes informados |
|---|---:|---:|---:|
| 2022 | 630 | 31.616.007,19 | 43.962 |
| 2023 | 592 | 29.352.078,71 | 37.145 |
| 2024 | 572 | 28.255.186,85 | 35.566 |
| 2025 | 494 | 24.803.345,22 | 31.819 |

Variación 2022–2025: −21,6% en número de empresas. No demuestra quiebras: puede reflejar cambios de tramo, actividad y otros factores. Promedio 2025: 50.209 UF en ventas y 64,4 trabajadores dependientes informados por empresa.

**Reproducibilidad:** [SII, Estadísticas de Empresas, actualización octubre 2026](https://www.sii.cl/sobre_el_sii/estadisticas_de_empresas.html), tabla “Estadísticas de Empresas por Tramo según ventas (5 tramos) y Actividad económica”, [archivo original PUB_TRAM5_ACT.xlsb](https://www.sii.cl/sobre_el_sii/empresas/PUB_TRAM5_ACT.xlsb), hoja Datos; filtros Año Comercial = 2022–2025, Actividad económica = “410010 - Construcción de edificios para uso residencial”, Tramo = Mediana. Para la primera tabla se incluyen los cinco tramos de 2025. Cifras preliminares y tributarias: trabajadores informados no equivale a dotación simultánea y pueden existir personas contabilizadas por varios empleadores.

**Límites comerciales:** las 494 son un universo de prospección por actividad declarada y tramo de ventas, no 494 clientes confirmados. Incluye casas y otras edificaciones residenciales, no distingue proyectos activos, altura, subcontratación, madurez digital ni pertenencia a un mismo grupo empresarial. Las 24,8 millones de UF corresponden a ventas del sector seleccionado, no ingresos del software ni presupuesto disponible para Águila.

- Mercado de referencia (empresas): 494 RUT de tamaño mediano en la actividad residencial.
- Mercado servible (SAM): subconjunto que ejecuta proyectos de departamentos en altura, tiene inspección y subcontratos y presenta el dolor; falta cuantificarlo.
- Mercado obtenible (SOM): empresas que efectivamente adoptan y pagan; se validará con pilotos. Una hipótesis de precios y conversión no es evidencia de mercado.
- Primer piloto: una constructora, una obra, un jefe de obra y un inspector, cinco baños como alcance propuesto. Capturar la línea base y comparar con el proceso asistido.

## 3. Evidencia y volumen de actividad (Chile)

Prioridad: fuentes publicadas 2024–2026; las fuentes más antiguas se conservan únicamente como antecedente histórico cuando aportan una medida directamente pertinente.

### 3.1 Evidencia reciente sobre la actividad y el problema

| Indicador | Fuente / período / población | Interpretación y límite |
|---|---|---|
| 45.400 viviendas vendidas en 2025, frente al promedio histórico de 55.000. | [CChC, Memoria 2025–2026, p. 25](https://contenido-api.cchc.cl/api/portal/files/documents/transparencia/informacion-consolidada/memoria-CChC-2025-2026.pdf#page=25). | Volumen del mercado inmobiliario medido por CChC, no viviendas construidas ni entregadas por medianas. |
| 92.176 departamentos nuevos en oferta y 8.680 ventas de departamentos en enero–marzo 2026; 31,9 meses para agotar stock al ritmo de ventas del trimestre. | [CChC, Informe Nacional Inmobiliario 1T 2026, p. 6](https://contenido-api.cchc.cl/api/portal/files/centro-de-informacion/informe-ventas-inmobiliarias/d3d8069b-2325-40c9-8663-61ecd5818243/informe-nacional-inmobiliario-ini-1er-trimestre-2026.pdf#page=6). | Escala de la actividad residencial; oferta no equivale a unidades por inspeccionar. |
| 82,06% de los requerimientos de departamentos ocurre durante el primer año; fase de inspección de 28–33 días en promedio frente a 11 días de ejecución de reparación. | [PlanOK, Reporte de Industria de Postventa Inmobiliaria Q1 2026, 7 julio 2026](https://www.planok.com/blog/reporte-de-industria-de-postventa-inmobiliaria-q1-2026). | Evidencia reciente de concentración temporal y tiempos de gestión en **postventa**, no preentrega; publicación de proveedor, resumen público sin detalle completo de muestra. |
| Pisos constituyen 12,6% de problemas reportados en departamentos. | [PlanOK, Reporte Q2 2025, 29 octubre 2025](https://www.planok.com/blog/reporte-postventa-inmobiliaria-q2-2025). | Justifica partir con revestimientos; no afirma que todos sean cerámicas huecas o puedan prevenirse con Águila. |
| Más de 71.000 requerimientos gestionados en plataforma PVI; 90% de proyectos analizados presentó al menos una de las cinco categorías recurrentes en sus primeros tres años. | [PlanOK, Q1 2025, 16 junio 2025](https://www.planok.com/blog/postventa-inmobiliaria-2025-informe). | Muestra de clientes del proveedor, no censo nacional ni tasa de defectos de departamentos. |
| 0,26 m²/persona-día de productividad laboral media; el cuartil inferior se sitúa en ≤0,19 y el superior en ≥0,30. | [CChC/CDT, IPLC 2025, publicado marzo 2026](https://www.cdt.cl/temas/noticias/edificacion-en-altura-posee-un-potencial-relevante-para-mejorar-su-productividad), 74 proyectos terminados en 2023–2024 de 25 empresas. | Evidencia de heterogeneidad de productividad en altura; no mide cierres de hallazgos ni el impacto de Águila. |
| 45,4% de empresas participantes declara innovar; 54,6% no lo hizo según los criterios de la encuesta; costo, escasez de tiempo y personal calificado figuran entre las barreras. | [CDT/CChC, Primera medición de innovación en la construcción, 2026](https://www.cdt.cl/temas/noticias/empresas-socias-de-la-cchc-impulsan-la-primera-medicion-de-innovacion-en-la-construccion). | Apoya el diseño de baja fricción, no prueba falta de digitalización de todas las medianas. |

### 3.2 Estudios aplicados de coordinación y calidad

- **Caso económico chileno, USM (2024):** una investigación en Condominio San Orlando estima $20.155.516 en reparaciones y $58.433.304 en pérdidas atribuibles a subcontratos, equivalentes al 9,03% de la pérdida total del proyecto (no del presupuesto de la obra). Es un caso de construcción en serie, no un promedio de la industria ni una pérdida que Águila pueda recuperar íntegramente. [Estudio de las pérdidas asociadas a interferencias entre subcontratos en proyectos inmobiliarios, pp. 5 y 39](https://repositorio.usm.cl/server/api/core/bitstreams/23ad1a98-7978-4f49-87f2-2d07e71f6ebe/content#page=39).
- **Universidad Mayor (2024):** estudio de coordinación y control de subcontratos de terminaciones en un proyecto habitacional de 141 unidades en dos torres; aborda costos, plazos y calidad. [Soriano Lemuy, propuesta de metodología](https://repositorio.umayor.cl/xmlui/handle/sibum/10140).
- **Universidad de Chile (2023):** investigación sobre problemas de posventa en viviendas nuevas de la RM y oportunidades de abordarlos desde el proceso constructivo con entrevistas a expertos y encuestas a usuarios. [Armijo Pérez, Soluciones del proceso constructivo](https://repositorio.uchile.cl/handle/2250/206642).

### 3.3 Antecedente histórico directamente pertinente (2020; fuera de la ventana priorizada)

[CChC/Matrix Consulting, resumen ejecutivo, p. 21](https://www.matrixconsulting.com/wp-content/uploads/2023/05/ResumenEjecutivo_Estudio_de_Productividad_Construccion2020.pdf#page=21) y [presentación CChC, lámina 10](https://old.cchc.cl/assets/landings/2020/informe-productividad/pdf/MatrixConsulting-Presentacion-CCHC-Viernes.pdf#page=10): datos de Calidad Cloud en aproximadamente 1.700 proyectos de altura desde 2017. El 21,7% de actividades controladas en terminaciones tenía observaciones en la primera revisión, frente a 10,2% en obra gruesa; 6,9 puntos porcentuales se reportaban solucionados y 14,8 no. El cociente 14,8/21,7 = 68,2% de las actividades observadas no tenía solución reportada. **No significa que 68,2% permaneciera físicamente sin reparar, ni que 21,7% requiriera retrabajo.** No encontramos una medición nacional reciente equivalente de cierre de observaciones previa a la entrega; usar este benchmark solo como antecedente histórico, no estimación actual.

### 3.4 Responsabilidad y límites de la evidencia

[BCN, Ley Fácil: calidad de la construcción](https://www.bcn.cl/portal/leyfacil/recurso/calidad-de-la-construccion), art. 18 LGUC: el propietario primer vendedor responde frente al comprador por daños derivados de defectos, sin perjuicio de acciones contra responsables. El plazo por fallas de terminaciones es de tres años desde la inscripción en el Conservador de Bienes Raíces; instalaciones y estructura tienen plazos distintos. La responsabilidad económica de la constructora se determina por la ley y sus relaciones contractuales; no confundirla automáticamente con la del primer vendedor.

No se ha encontrado una fuente chilena reciente representativa que pruebe:
- el porcentaje de obras medianas que registra hallazgos exclusivamente en WhatsApp o planillas, el porcentaje que no se cierra antes de la entrega o una causalidad entre ambos;
- que la mediana sea el tamaño con mayor incidencia de fallas, ni el costo medio de postventa atribuible a este flujo;
- ahorros de 2–5% del costo directo, retenciones universales o retorno de inversión de Águila.

Los datos públicos justifican investigar el dolor y el segmento; las causas específicas, el costo evitado y la eficacia de la solución requieren validación de terreno. No extrapolar PlanOK a toda la industria ni el caso académico a las 494 empresas.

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

## 6. Usuarios y principal afectado

| Rol | Necesidad / dolor | Relación con Águila |
|---|---|---|
| **Inspector de calidad en terreno (usuario primario)** | Registrar y validar el cierre de observaciones, evitar duplicación de trabajo y localizar evidencia. | Captura, revisa protocolos y valida cierre tras verificar la reparación. |
| **Jefe o encargado de obra (usuario gestor y principal afectado operativo)** | Coordina partidas, plazos y responsables; necesita saber qué unidades tienen pendientes antes de entregarlas. | Revisa bandeja, asigna responsables y gestiona pendientes; toma decisiones según sus atribuciones. |
| Constructora mediana (principal afectado económico / cliente B2B) | Exposición a retrabajos, atrasos, horas administrativas y responsabilidades contractuales. | Gerencia de construcción u operaciones autoriza el piloto/compra. |
| Subcontratista | Recibir instrucciones precisas y demostrar corrección. | Participa como responsable; su canal de carga/aviso debe validarse según el alcance operativo. |
| Propietario/ocupante (beneficiario final), inmobiliaria (mandante/primer vendedor) | Calidad y entrega; riesgo de postventa. | Beneficiarios indirectos; no son el usuario principal del MVP. |

El cargo concreto que autoriza entregas, pagos y cierre puede ser distinto entre empresas (jefe de obra, administrador, calidad o ITO). Validar atribuciones y separación de funciones; Águila no sustituye la inspección profesional ni crea facultades contractuales.

## 7. Indicadores para evaluar la solución

| Indicador | Definición | En Águila |
|---|---|---|
| **Cierre verificado antes de la entrega (KPI principal)** | Hallazgos detectados antes de la entrega programada y cerrados con validación humana antes de esa fecha / hallazgos detectados antes de esa fecha. | Comparar cohorte y fecha de corte iguales; incluir pendientes. |
| Tiempo de registro | Minutos desde la detección hasta crear el hallazgo. | Medido por la app. |
| Tiempo de derivación | Minutos desde el registro hasta notificar al responsable. | Medido por el backend. |
| Tiempo de cierre | Tiempo desde el registro hasta el cierre validado. | Base del cumplimiento de plazo (SLA). |
| Trazabilidad | % de hallazgos con responsable, cláusula, estado, foto antes/después e historial. | Objetivo: 100 % de los registrados. |
| Aprobación a la primera (FTR) | % de reparaciones aceptadas en la primera revisión. | Entra al índice de recontratación. |
| Reincidencia | Hallazgos repetidos por subcontratista, partida o causa. | Entra al índice de recontratación. |
| Carga administrativa | Tiempo dedicado a registrar y gestionar un hallazgo. | Comparar con la práctica actual en entrevistas. |

Estos indicadores necesitan una línea base. El prototipo puede medir su propio flujo, pero no demostrar ahorros reales sin una comparación en terreno.

## 8. Hipótesis de solución y MVP

Águila es un agente que corre en el celular del inspector. Guía la inspección del recinto según el Manual de Tolerancias CChC, estructura cada hallazgo, propone responsable, cláusula y plazo, y lo deriva tras validación humana. Conserva estado e historial, se apoya en evidencia antes/después y verificación humana y resume el desempeño de cada subcontratista en un índice con nivel de certeza según cuántas unidades respaldan el dato.

**Demo del domingo (un flujo completo):** inspector detecta una cerámica con sonido anómalo y registra evidencia → Águila propone hallazgo y responsable/plazo según configuración disponible → encargado revisa la bandeja y confirma la gestión → se incorpora evidencia de reparación → inspector verifica físicamente cuando sea necesario y valida cierre → tablero registra estado y tiempos. Los reportes parciales y las capturas adicionales no implican cierre. Mostrar solo notificaciones, bloqueos o asignaciones efectivamente probados; indicar si el envío es simulado. El índice histórico es experimental.

**Principios:** la decisión final (cerrar, retener, recontratar) siempre es humana; los datos de demo son simulados y se declaran como tales.

## 9. Preguntas para el mentor

1. ¿Qué tamaño de constructora presenta mejor encaje para este flujo? ¿Puede identificar una mediana de edificación en altura que acepte pilotearlo?
2. En las obras que conoce, ¿qué defectos de terminaciones generan más postventa? ¿El baño es un buen caso para empezar?
3. ¿Puede describir un hallazgo real reciente, desde que se detectó hasta que se cerró? ¿En qué paso se perdió más tiempo?
4. ¿Quién registra hoy los hallazgos, por qué canal, y quién tiene la facultad de exigir la reparación al subcontratista?
5. ¿Se retiene hoy el Estado de Pago por defectos abiertos? ¿Con qué evidencia?
6. ¿Existe algún registro del desempeño de subcontratistas entre obras? ¿Quién decide la recontratación?
7. ¿Tiene alguna cifra o estudio del costo de postventa sobre el costo directo que podamos citar?
8. ¿Qué sistema o procedimiento existente deberíamos complementar en vez de duplicar?
9. Si solo pudiéramos demostrar un flujo, ¿cuál lo convencería de pilotearlo y con qué indicador?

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
