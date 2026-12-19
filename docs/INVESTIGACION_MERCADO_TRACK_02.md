# Águila 2.0 — Encaje con Track 02 e investigación de mercado

**Equipo 1X100 · Hack 2026 CChC · 19 de diciembre de 2026**  
**Estado:** documento de estrategia y validación; hipótesis comerciales, no resultados de piloto.

Complementa el [Documento Cero](DOCUMENTO_CERO_AGUILA_V2.md), [Problema para el pitch](PROBLEMA_PITCH.md) y [Fundamentación del problema](FUNDAMENTACION_PROBLEMA.md). Para describir lo que funciona en la demo, prevalece el [README vigente](../README.md) y las pruebas realizadas; los documentos de visión anteriores contienen características que no deben prometerse como operativas.

## 1. Requisito del cliente: Track 02 — Agentes para la obra

El desafío pide apoyo directo a la ejecución cotidiana en terreno. Incluye planificación, avance, coordinación, seguridad, calidad y bodega; identifica a jefaturas de obra, oficina técnica, capataces, prevención y subcontratistas. Las condiciones explícitas son partir de una rutina real y considerar el poco tiempo, la mala conectividad y la multiplicidad de personas.

**Elegimos calidad y coordinación de correcciones, no todos los ámbitos del track.**

| Requisito | Respuesta de Águila | Evidencia de aceptación propuesta |
| --- | --- | --- |
| Rutina real, todos los días | Inspección interna de terminaciones de departamentos antes de liberar una partida o entregar la unidad | Recorrer un baño real con el inspector |
| Poco tiempo | Guía por control, captura directa de fotografía/audio, estado y reporte | Medir tiempo completo frente a rutina habitual |
| Mala conexión | PWA con protocolos precargados, persistencia local en IndexedDB y sincronización posterior | Modo avión, pausa, recarga y recuperación sin perder datos |
| Muchas personas | Informe a bandeja del encargado, responsable de corrección y revisión autorizada | Conservar quién registró, revisó y resolvió; probar caso sin encargado |
| Agente que acompaña la ejecución | Conserva alcance y progreso, guía siguiente control, solicita evidencia y deja pendientes hasta decisión humana | Mostrar un control postergado, reporte parcial y cierre revisado |
| Resultado para la obra | Menor retraso de comunicación y seguimiento de correcciones | Comparar tiempo hasta observación válida y cierre verificado |

No buscamos reemplazar el juicio técnico, planificar toda la obra ni vigilar trabajadores. El equivalente a una restricción de la reunión semanal, en nuestro caso, es **una observación que debe quedar corregida y revisada antes de continuar**.

### Momento de uso: recorrido de calidad

1. **Antes del recorrido:** el inspector selecciona unidad y confirma el protocolo aplicable. Puede partir de un plano PDF; la extracción de rótulos no sustituye la revisión del plano.
2. **Durante la visita:** recorre el baño; el agente guía los controles de cerámica, sellos y desagüe; registra evidencia y resultado humano. Si no se puede evaluar un control, lo posterga; no lo da por conforme.
3. **Con mala señal:** conserva los datos en el dispositivo y continúa con protocolos precargados. No afirma que el encargado recibió algo mientras el informe sigue local.
4. **Al volver la señal:** sincroniza y emite un informe a la bandeja de obra. Si falta asignación, el sistema debe distinguir ese estado de una notificación entregada.
5. **Durante la coordinación:** la jefatura u oficina técnica define responsable/plazo de corrección; el subcontratista recibe la instrucción por el canal acordado. Si una integración no existe, se muestra coordinación manual asistida, no envío simulado como real.
6. **Reinspección:** se incorpora evidencia posterior. Una persona autorizada revisa y decide el cierre; permanece pendiente si falta evidencia. El siguiente informe refleja el avance.

## 2. Problema, cliente y afectado

**Problema central:** en la etapa de terminaciones, registrar, comunicar y resolver desviaciones de calidad exige trabajo repetido y coordinación entre distintos actores. Si las observaciones no llegan oportunamente al encargado, no tienen responsable o se cierran sin comprobación, se dificulta corregir antes de que se acumulen retrabajos y atrasos.

**Hipótesis causal:** registro disperso (papel, Excel, fotos y chats), criterios desiguales, transcripción manual y seguimiento fragmentado → demora y falta de visibilidad → correcciones tardías, reinspecciones y costos evitables. Debe validarse con incidentes reales; no presupone que todas las empresas carezcan de sistemas.

**Propuesta:** Águila acompaña el recorrido del inspector desde su celular, guía los controles, registra evidencia y transforma el resultado en un informe accionable, con seguimiento y revisión humana de la corrección, incluso cuando la conectividad es intermitente.

| Actor | Papel y necesidad |
| --- | --- |
| Inspector/profesional de calidad | Usuario primario: realizar controles sin omitirlos y registrar evidencia con menor esfuerzo |
| Jefatura de obra/capataz | Usuario operativo: priorizar pendientes y coordinar correcciones antes de continuar |
| Oficina técnica/encargado de calidad | Revisa el alcance, facilita responsable y valida la evidencia de cierre según permisos |
| Subcontratista | Ejecuta la reparación; participa sin duplicar documentación |
| Administrador de obra/gerencia de construcción u operaciones | Comprador económico: responde por costos y plazos |
| Constructora | Principal afectada económicamente; la inmobiliaria/mandante y el usuario final también pueden sufrir las consecuencias |

### Perfil de cliente ideal (ICP)

Constructora mediana de edificación residencial en altura en Chile, inicialmente RM, con obras activas en terminaciones, unidades repetitivas, varios subcontratistas y personal de calidad/terreno. El SII define mediana por ventas anuales superiores a 25.000 y hasta 100.000 UF. Priorizar empresas donde exista volumen suficiente de inspección y un interlocutor con presupuesto. Las grandes tienen potencial, pero mayores exigencias de integración, seguridad y compras; micro/pequeñas pueden tener menor volumen y capacidad de pago.

**¿Vitamina o analgésico?** Organizar fotos es una vitamina; reducir reinspecciones, impedir la pérdida de observaciones y evitar retrabajos evitables es una hipótesis de analgésico. El dolor es de la constructora, no del modelo de IA.

### Evidencia chilena y límites

- CChC/CDT, informe IPLC 2025 difundido el 10-03-2026: 74 proyectos en altura construidos en 2023–2024, de 25 empresas; productividad promedio de 0,26 m²/persona-día frente a 0,24 en 2020. Es contexto de productividad, no una medición de nuestro ahorro. [Fuente](https://www.cdt.cl/temas/noticias/edificacion-en-altura-posee-un-potencial-relevante-para-mejorar-su-productividad).
- PlanOK, septiembre de 2026: describe la transcripción manual durante preentrega y refiere recorridos de 30–90 min de la guía CChC. Es fuente comercial y una rutina con comprador, distinta de nuestra inspección interna. [Fuente](https://www.planok.com/blog/punch-list-digital-preentrega-viviendas).
- PlanOK 2026 reporta 78% de satisfacción neta en preentrega y 54% en postventa, a partir de un estudio citado en su publicación. Es un indicador posterior a la ejecución, no evidencia causal ni % de defectos atribuibles a falta de registro. [Fuente](https://www.planok.com/blog/satisfaccion-en-la-postventa-inmobiliaria-chile).
- CChC/Matrix 2020 documentó problemas de disponibilidad y calidad de datos operacionales. [Estudio, p. 17](https://catalogo.extension.cchc.cl/documentos/documentos/45117-2.pdf#page=17). Es un antecedente histórico, no debe presentarse como medición 2026. Ver evidencia adicional y advertencias en [FUNDAMENTACION_PROBLEMA.md](FUNDAMENTACION_PROBLEMA.md).

No contamos con un promedio nacional reciente del costo de una observación mal gestionada, ni evidencia causal de reducción de postventa por Águila. No citar porcentajes de ahorro como resultados.

### Costo anual ilustrativo por empresa

| Componente | Supuesto (no promedio de mercado) | CLP/año |
| --- | --- | ---: |
| Registro/transcripción | 1.200 observaciones × 10 min × $12.000/h | $2.400.000 |
| Reinspecciones adicionales | 100 × 30 min × $12.000/h | $600.000 |
| Correcciones tardías potencialmente evitables | 15 × $100.000 | $1.500.000 |
| Exposición total | Sin duplicación de costos; validar con registros | $4.500.000 |

Si se reduce 30–50% de la carga administrativa y 20% de las correcciones tardías, el beneficio ilustrativo sería $1,02–1,5 millones (sin contar ahorro de reinspecciones); agregando 30–50% de reinspecciones se llega a $1,2–1,8 millones. No es ahorro garantizado. Con un ticket anual de $1,8 millones, el escenario base puede no justificar la compra: buscar mayor volumen y medir el retorno real.

## 3. Tamaño de mercado bottom-up

Fuente: [SII, estadísticas de empresas](https://www.sii.cl/sobre_el_sii/estadisticas_de_empresas.html), actualización octubre 2026, año comercial 2025; [archivo por tramo de ventas y actividad](https://www.sii.cl/sobre_el_sii/empresas/PUB_TRAM5_ACT.xlsb), hoja Datos, código de actividad 410010 (construcción de edificios para uso residencial). Empresas con ventas: micro 5.023, pequeñas 2.325, medianas 494, grandes 388; total 8.230. Las cifras no identifican por sí mismas edificios en altura, obras activas o intención de compra.

Medianas 2022: 630; 2023: 592; 2024: 572; 2025: 494 (−21,6% frente a 2022). Cambios de tramo o actividad pueden explicar parte de la variación; no interpretar como tasa de cierres.

Supuestos: 3 UF por obra-mes × 12 × 1,2 obras-año equivalentes por cliente = aproximadamente $1,8 millones de ingreso anual por empresa (ACV). Conversión de referencia al 18-12-2026: UF $41.574,08; dólar observado $1.012,70 ([Banco Central](https://si3.bcentral.cl/Bdemovil/BDE/IndicadoresDiarios)). CLP sin impuestos.

| Mercado | Cálculo | Cuentas | CLP/año | USD/año aprox. |
| --- | --- | ---: | ---: | ---: |
| TAM Chile (techo segmento mediano-grande) | 494 + 388 | 882 | $1.587.600.000 | 1.568.000 |
| Universo inicial mediano | 494 × ACV | 494 | $889.200.000 | 878.000 |
| SAM conservador | 25% de 494 | 124 | $223.200.000 | 220.000 |
| SAM base | 35% de 494 | 173 | $311.400.000 | 307.500 |
| SAM optimista | 45% de 494 | 222 | $399.600.000 | 395.000 |
| SOM conservador, año 3 | 8 empresas activas | 8 | $14.400.000 | 14.200 |
| SOM base, año 3 | 20 empresas activas | 20 | $36.000.000 | 35.550 |
| SOM optimista, año 3 | 30 empresas activas | 30 | $54.000.000 | 53.300 |

TAM = universo potencial × ticket; SAM = subconjunto compatible (filtros de tipología, volumen y operación); SOM = cuentas activas alcanzables. Los filtros 25/35/45% y el ticket no son datos oficiales. La estimación SAM es nacional; RM es el foco inicial de prospección, no existe todavía un conteo RM específico. SOM base supone capturar 11,6% del SAM; hipótesis ambiciosa. Como referencia comercial: 100 cuentas calificadas, 50 reuniones, 30 pilotos, 24 contratos y 4 bajas en tres años; no es un pronóstico. El nicho chileno es acotado para escala de venture capital; podría sostener un SaaS especializado si demuestra retención y margen.

### Expansión regional (escenario, no TAM de toda Latinoamérica)

[Data México/INEGI, DENUE mayo 2026](https://www.economia.gob.mx/datamexico/es/profile/industry/residential-building-construction): 6.316 unidades económicas en edificación residencial (2361), 440 de 51–100 trabajadores y 438 en el tramo superior. [Camacol, cifras a mayo de 2026 reproducidas por Vivienda.com.co](https://vivienda.com.co/crisis-construccion-vivienda-425-constructoras/): 1.093 desarrolladores activos, 2.670 proyectos. No son unidades comparables al SII; se usan solo para construir una hipótesis.

| País | Cuentas proxy | Ajuste | CLP/año al ticket chileno |
| --- | ---: | --- | ---: |
| Chile | 882 | Medianas y grandes | $1.587.600.000 |
| México | 702 | 80% de 878; proxy de cuentas distintas | $1.263.600.000 |
| Colombia | 547 | 50% de 1.093; proxy de tamaño compatible | $984.600.000 |
| Total | 2.131 | Escenario exploratorio | $3.835.800.000 (USD 3,79 MM) |

SAM regional ilustrativo: Chile 173 + 35% de las cuentas proxy de México y Colombia (aprox. 246 + 191) = 610; CLP $1.098 millones/año (USD 1,08 MM). SOM de expansión, años 3–4: 40 cuentas (20 Chile, 10 México, 10 Colombia), $72 millones (USD 71.100). Requiere validar deduplicación, normativas, capacidad de pago, canales y CAC locales. No constituye una estimación integral de Latinoamérica.

## 4. Competencia y diferenciación demostrable

| Competidor/sustituto | Función | Precio público / referencia | Qué probar frente a él |
| --- | --- | --- | --- |
| [Calidad Cloud](https://www.calidadcloud.com/precios) | Protocolos, no conformidades, trabajo offline y cierre verificado | Página consultada: planes 3–5 UF/obra-mes; [otra versión localizada](https://www.calidadcloud.com/precios?hsLang=es-cl) muestra 5–8 UF. También plan gratuito. Cotizar módulos e implementación | Tiempo de primera observación válida y menor esfuerzo de preparación |
| [Foco Calidad](https://focoenobra.com/foco-calidad/) | PIE, registros de inspección, recepciones y no conformidades | Cotización | Guía específica de control y evidencia requerida |
| [PlanOK](https://www.planok.com/planok-postventa) | Entregas, inspecciones y postventa, con trabajo offline | Cotización | Intervenir en inspección interna mientras ejecuta la obra |
| [PlanRadar](https://www.planradar.com/) | Tickets, documentación, planos y flujos de terreno | [Planes por usuario](https://www.planradar.com/pricing/) sujetos a país | Facilidad de uso y especialización local |
| [Fieldwire](https://www.fieldwire.com/pricing/) | Tareas, planos, checklists y reportes | Gratis limitado; Pro USD 39/usuario-mes y Business USD 64 con pago anual | Modelo por obra y rutina guiada |
| [iConstruye](https://www.iconstruye.com/) | ERP, compras, contratos y gestión de obra | Cotización | Complementarlo con evidencia de terreno; integración futura |
| WhatsApp, papel, Excel, correo | Bajo costo y familiaridad | Costo marginal bajo; trabajo manual | Trazabilidad, tiempo y continuidad medibles |

No afirmar que estos productos carecen de IA, offline, seguimiento o cierre. Ya existen competidores fuertes; no se ha demostrado una ventaja exclusiva ni una queja generalizable. Los precios pueden cambiar por localización, plan o fecha.

**UVP:** ayudar al inspector a realizar correctamente una visita con poco tiempo y señal intermitente, registrar evidencia suficiente, mantener controles pendientes visibles y entregar un informe que permita coordinar una corrección verificable. La ventaja debe medirse por tiempo y completitud, no por un listado de tecnologías.

**Moat potencial (todavía no consolidado):** protocolos versionados y revisados por especialistas, evidencia antes/después etiquetada con autorización, resultados de revisión humana, aprendizaje sobre partidas repetitivas, integración con sistemas y canales sectoriales. La IA pública y PostgreSQL no constituyen un foso. Evitar usar información de clientes para entrenamiento sin autorización.

## 5. Monetización y economía por cliente

- Suscripción por obra activa: 2–3 UF/mes ($83.148–$124.722); plan empresa de hasta dos obras simultáneas 4,5–6 UF/mes (hipótesis).
- Licencia por etapa/proyecto: 20 UF por 8 meses o 30–36 UF por año; piloto acompañado de 30 días a 4–6 UF. Cotizar y comprobar valor; no confundir piloto pagado con precio permanente.

| Variable | Conservador | Base | Optimista |
| --- | ---: | ---: | ---: |
| ACV | $900.000 | $1.800.000 | $3.000.000 |
| Margen bruto | 60% | 75% | 80% |
| Permanencia | 1,25 años | 2 años | 3 años |
| CAC | $1.200.000 | $900.000 | $1.200.000 |
| LTV = ACV × margen × duración | $675.000 | $2.700.000 | $7.200.000 |
| LTV/CAC | 0,56 | 3 | 6 |

CAC hipótesis: $600.000–$1.200.000 por venta directa/referido; $1,2–2,5 millones por prospección intensiva. Incluir tiempo de fundadores, viajes, oportunidades fallidas y marketing. Recuperación CAC base: 8 meses. Costo directo máximo compatible con margen base: $37.500/mes por cuenta (infraestructura, modelos, almacenamiento, soporte). Ciclo comercial tentativo: 2–6 semanas a piloto, 1–3 meses a contrato mediano y 3–6+ meses corporativo. No hay observaciones propias de CAC, churn, margen o disposición de pago. Riesgo clave: la obra termina; retener la cuenta mediante su siguiente obra.

## 6. MVP y profundidad técnica: estado vigente, no promesas

El [README](../README.md) documenta PWA React/Vite, IndexedDB y FastAPI con SQLite WAL por defecto y opción [PostgreSQL por obra](POSTGRES.md). Los protocolos de demo se cargan desde [YAML versionado](../config/inspection_protocols.yaml), no afirmar que el MVP recupera toda la normativa de PostgreSQL. La visión semántica externa permanece desactivada por defecto y la prueba acústica comparativa FFT es experimental. El catálogo de controles es ampliable; ni la extracción de rótulos de planos ni la comparación acústica certifican cumplimiento. 

| Capacidad | Estado y límite |
| --- | --- |
| Inspección guiada y alcance confirmado | Documentada en README; mostrar una unidad y un baño |
| Captura foto/audio, estado y almacenamiento local | Documentada; probar físicamente permisos, modo avión, recarga |
| Informe parcial y actualización | Documentada; distinguir completitud de cumplimiento |
| Bandeja por obra y asignación | Documentada; no equiparar recepción interna a notificación externa |
| Foto nueva y revisión de cierre | Documentada; foto adicional no cierra automáticamente |
| VLM semántico, corpus normativo PostgreSQL | Evolución/validación adicional; no depende de ello la demo |
| ERP, retenciones, índice contractual validado, drones | Fuera del flujo esencial; no prometer acciones automáticas |

Completitud = controles evaluados / aplicables; cumplimiento = conformes / evaluados. El denominador corresponde al alcance confirmado; no aplicables se excluyen con motivo. Los postergados permanecen visibles. Mostrar ambas tasas y sus denominadores para evitar que una visita incompleta parezca una unidad certificada.

**Demostración del domingo:** control de un baño (cerámica/sellos), evidencia, un control postergado, persistencia sin señal, sincronización, informe parcial a bandeja, evidencia posterior y revisión autorizada. Si el análisis acústico no es concluyente, solicitar repetir/verificar; jamás declarar cerámica defectuosa o conforme a partir del audio solo. Usar datos ficticios identificados. La aplicación que se presenta el domingo 20 puede pilotearse el lunes 21 únicamente si se prueba en celular real, se autoriza el acceso a obra y se configuran identidad, permisos, protocolos y responsable. No afirmar que ya se probó el piloto.

## 7. Barreras regulatorias y de adopción

- [LGUC, calidad de la construcción](https://www.bcn.cl/portal/leyfacil/recurso/calidad-de-la-construccion): responsabilidades por fallas; la evidencia apoya la revisión, no sustituye la recepción, ITO ni certificación.
- OGUC, DS 50, pliegos RIC SEC, RIDAA y manuales CDT/CChC: revisar artículo, versión, excepciones, etapa y método de verificación con especialista. Manuales técnicos no equivalen automáticamente a norma legal. Una foto no mide distancias sin referencia, presiones/pendientes sin instrumento ni prestaciones ocultas; si no hay evidencia suficiente, dejar pendiente y escalar a profesional.
- Ley 19.628 de protección de datos; [Ley 21.719](https://www.bcn.cl/leychile/navegar?idNorma=1209272), cuya entrada en vigor se desplazó al 15-10-2027 según [Ley 21.855](https://www.bcn.cl/leychile/navegar?idNorma=1230520). Minimizar imágenes de personas, controlar acceso, separar obras, definir retención y eliminación, acuerdos con proveedores, cifrado y respuestas a incidentes. No reconocimiento facial.
- Facturación e IVA: validar tratamiento con asesor tributario según el servicio. No realizar descuentos, pagos ni sanciones automáticas.
- Riesgos: resistencia al cambio, competidores ya instalados, permisos de acceso a obra, conexión intermitente, datos sensibles en dispositivo, sesgo/errores de modelos, rotación de equipos y finalización de proyectos. Mitigar con piloto acotado, configuración rápida, registro local seguro con dispositivo confiable, revisión humana y eventual integración.

## 8. Validación comercial en cuatro semanas

15–20 entrevistas, al menos 10 empresas; incluir inspectores, jefatura/capataz/oficina técnica y compradores. No vender al comienzo. Preguntar por conducta pasada:

1. Describe el último hallazgo de calidad desde detección hasta cierre. ¿Quién participó y qué documentos/canales se utilizaron?
2. ¿Qué defecto llegó a una etapa posterior y cuánto costó corregirlo? ¿Hay evidencia de ese costo?
3. ¿Cómo compruebas hoy qué pendientes fueron resueltos y quién autorizó el cierre?
4. ¿Cuánto tiempo dedicaste la última semana al registro, aviso y reinspección? ¿Qué ocurre cuando no hay señal?
5. ¿Qué herramienta compraron recientemente para terreno, quién aprobó y con qué presupuesto?

| Semana | Entregable |
| --- | --- |
| 1 | Entrevistas y línea base de tiempos/costos; identificar tres empresas |
| 2 | Acordar uno o dos protocolos de baño con especialista, probar celular, modo avión, permisos y sincronización |
| 3 | Dos o tres pilotos, 50–100 observaciones reales, comparación con rutina habitual en unidades/controles equivalentes |
| 4 | Resultados, oferta comercial, al menos dos compromisos pagados; decisión continuar/ajustar/detener |

Metas iniciales, no resultados: ≥30% reducción mediana de minutos entre detección y observación válida; ≥90% registros completos; ≥80% participantes activos semanalmente; 100% hallazgos críticos revisados por persona autorizada; cero cierres automáticos; ninguna pérdida/duplicación en prueba offline; dos pilotos pagados. Si se habilita VLM, evaluar falsos positivos (<20% como umbral exploratorio) y falsos negativos por categoría con etiquetas expertas; no usar precisión como garantía de seguridad. Medir tiempo de derivación, cierre y reincidencia por separado. El PMF no se demuestra en cuatro semanas: se obtiene una señal para seguir invirtiendo esfuerzo.

Canales: (1) red CChC/CDT y mentores para pilotos; (2) prospección directa de jefaturas y gerencias por referencias y LinkedIn; (3) alianzas con especialistas de calidad/inspección respetando su independencia. CORFO/Start-Up Chile son apoyo potencial, no sustituto de compradores.

### Preguntas al mentor (previas al piloto)

- ¿En qué momento de la jornada usarían el agente? ¿Qué paso no puede tardar más de uno o dos minutos?
- ¿Qué pasa con la inspección al perder señal o cambiar de teléfono? ¿Cuándo deben llegar los informes?
- ¿Quién tiene autoridad para asignar la corrección y quién valida el cierre?
- ¿Qué control de baño causa retrabajo frecuente y qué evidencia es suficiente para juzgarlo?
- ¿Qué software utilizan ya y qué parte del trabajo sigue siendo manual? ¿Podemos medir una visita real el lunes?
- ¿Quién puede autorizar un piloto y qué indicador justificaría contratar una suscripción?

## 9. Pitch propuesto

> Cada día, un inspector recorre departamentos en terminaciones. Encuentra observaciones, registra fotos y avisa a distintos responsables. Con poco tiempo y mala señal, lo difícil no es solo ver el defecto: es dejarlo registrado, transmitirlo y comprobar que se corrigió antes de continuar.
>
> Águila es un agente de terreno que acompaña esa rutina desde el celular. Guía los controles, conserva el avance incluso sin conexión y prepara un informe accionable para el encargado de obra. Cuando llega la evidencia de corrección, una persona autorizada decide el cierre.
>
> Nuestro cliente inicial son las constructoras medianas de edificación residencial: el SII registra 494 empresas de ese segmento amplio en 2025. Partimos con un baño porque podemos probar todo el ciclo en una sola visita. No hacemos vigilancia ni certificación automática: ayudamos a la obra a cerrar sus pendientes con evidencia.
>
> **Águila: detectar, registrar y corregir antes de que avanzar cueste más.**

| Criterio de jurado | Qué mostrar |
| --- | --- |
| Originalidad e impacto | Rutina concreta asistida, evidencia suficiente y continuidad de pendientes; no afirmar exclusividad |
| Profundidad técnica | Estado persistente de visita, reglas, evidencia, gestión de insuficiencia, revisión humana, sincronización idempotente documentada |
| Valor de uso | Menor carga de registro y coordinación de correcciones; demostrar flujo completo |
| Viabilidad | Captura en celular, sin CCTV ni hardware adicional; piloto condicionado a pruebas y permisos |

**Decisión:** avanzar a validación, no ampliar de inmediato el producto. El principal riesgo comercial es duplicar plataformas existentes sin ahorrar tiempo suficiente. La ventaja, el retorno, el TAM abordable y la capacidad de despliegue todavía son hipótesis; el documento no sustituye las pruebas de terreno.
