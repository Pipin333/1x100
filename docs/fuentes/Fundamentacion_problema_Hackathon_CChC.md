---
origen: Fundamentacion_problema_Hackathon_CChC.docx (18-12-2026)
nota: Conversión literal a Markdown del documento de trabajo original del equipo. Su caso de ejemplo (maquinaria, logística, seguridad) es más amplio que el foco de Águila en terminaciones; se conserva como fuente de evidencia y preguntas. La versión vigente está en docs/FUNDAMENTACION_PROBLEMA.md.
---

Fundamentación del problema para la hackathon CChC \| 18 de diciembre de
2026

# 1. Definición del problema

Durante la ejecución de una obra, los trabajadores detectan desviaciones
operacionales, problemas logísticos y condiciones de riesgo que
requieren una respuesta oportuna. Según el diagnóstico inicial del
equipo, los avisos dependen de comunicaciones manuales, los registros
son incompletos y la información demora en llegar a quienes pueden
actuar.

Esta brecha entre la detección de un problema y su resolución puede
prolongar las interrupciones, dificultar la coordinación y limitar la
capacidad de gestionar riesgos y tomar decisiones basadas en evidencia.
El desafío consiste en hacer que cada aviso sea oportuno, accionable y
trazable.

# 2. Evidencia sectorial

Chile: la Comisión Nacional de Productividad estimó una brecha promedio
de productividad de 49 puntos porcentuales entre la construcción chilena
y los países referentes de la OCDE (2000–2018). Identificó oportunidades
de mejora en coordinación, supervisión y métodos de trabajo. [<u>CNP,
Productividad en el sector de la construcción
(2020).</u>](https://cnep.cl/estudios-publicados/sectores-y-areas-transversales/productividad-sector-construccion-2020)

La CChC y Matrix Consulting identificaron dificultades de disponibilidad
y calidad de los datos de obra, y destacaron la necesidad de capturar y
estructurar datos operacionales para analizarlos. [<u>CChC, Estudio de
productividad (2020), p.
17.</u>](https://catalogo.extension.cchc.cl/documentos/documentos/45117-2.pdf#page=17)

Estados Unidos: una encuesta sectorial atribuyó el 48% de los retrabajos
a problemas de comunicación (26%) e información (22%). Es evidencia
internacional, no una estimación chilena. [<u>PlanGrid y FMI,
Construction Disconnected (2018), p.
19.</u>](https://www.autodesk.com/blogs/construction/wp-content/uploads/2023/03/Construction_Disconnected.pdf#page=19)

En seguridad, el compendio de SUSESO contempla la investigación,
registro y reporte de sucesos peligrosos en sectores como la
construcción, en el marco del D.S. N.º 44. [<u>SUSESO, Sistema de
registro de incidentes
peligrosos.</u>](https://www.suseso.gob.cl/613/w3-propertyvalue-137158.html)

# 3. Árbol del problema

| **Nivel**                 | **Descripción**                                                                                                        |
|---------------------------|------------------------------------------------------------------------------------------------------------------------|
| Causas hipotéticas        | Registros inexistentes o dispersos; comunicación manual y lenta; seguimiento informal y responsabilidades poco claras. |
| Problema central          | Gestión tardía y poco trazable de incidencias en obra.                                                                 |
| Consecuencias potenciales | Pérdidas de productividad, descoordinación logística, interrupciones prolongadas y exposición a riesgos.               |

# 4. Manifestaciones observables

| **Situación**                           | **Consecuencia potencial**                                 |
|-----------------------------------------|------------------------------------------------------------|
| Maquinaria detenida                     | Tiempo improductivo mientras se coordina una solución.     |
| Camión o material fuera de programación | Espera, congestión y retrasos en suministros.              |
| Condición insegura detectada            | Demora en activar la respuesta preventiva correspondiente. |

Flujo actual hipotético: detección → aviso informal → identificación del
responsable → respuesta → resolución. Sin un registro persistente,
resulta difícil reconstruir qué sucedió, cuánto demoró y cómo evitar la
recurrencia.

# 5. Indicadores para evaluar la solución

| **Indicador**        | **Definición**                                              |
|----------------------|-------------------------------------------------------------|
| Tiempo de registro   | Minutos desde el aviso hasta crear la incidencia.           |
| Tiempo de derivación | Minutos desde el registro hasta notificar al responsable.   |
| Tiempo de resolución | Tiempo desde el reporte hasta el cierre validado.           |
| Trazabilidad         | Porcentaje de reportes con responsable, estado e historial. |
| Carga administrativa | Tiempo dedicado a registrar y gestionar el aviso.           |
| Recurrencia          | Número de incidencias repetidas por categoría o causa.      |

Estos indicadores requieren una línea base. El prototipo puede medir su
propio flujo, pero no demostrar ahorros reales sin una comparación en
terreno.

# 6. Preguntas para el mentor

Objetivo: confirmar el problema, acotar un caso de uso y acordar qué
evidencia hará convincente la demostración del domingo.

1.  ¿Cuál de los tres dolores (maquinaria, logística o seguridad) ocurre
    con mayor frecuencia y genera mayor impacto en las obras que conoce?

2.  ¿Puede describir una incidencia real reciente, desde que alguien la
    detectó hasta que se resolvió? ¿En qué paso se perdió más tiempo?

3.  ¿Quién reporta normalmente, por qué canal, quién recibe el aviso y
    quién tiene facultad para resolverlo?

4.  ¿Qué información se pierde con mayor frecuencia? ¿Existen registros,
    tiempos de respuesta o datos históricos que podamos usar como línea
    base?

5.  ¿Qué canales, dispositivos y restricciones de conectividad tienen
    los trabajadores en terreno? ¿Qué haría que reportar fuese más fácil
    que la práctica actual?

6.  ¿Qué decisiones debe validar un supervisor y cuáles son delegables?
    ¿Qué alertas deben seguir protocolos inmediatos sin esperar al
    agente?

7.  ¿Qué sistema o procedimiento existente deberíamos complementar, en
    vez de duplicar?

8.  Si el domingo solo pudiéramos demostrar un flujo completo, ¿cuál
    consideraría más valioso? ¿Qué indicador o resultado lo convencería
    de pilotearlo?

# 7. Validación rápida con usuarios de obra

- ¿Cómo informa hoy una incidencia y cuánto tarda en llegar al
  responsable?

- ¿Quién la registra y cómo comprueba que se resolvió?

- ¿Recuerda un problema o pérdida causada por un aviso tardío? ¿Puede
  estimar su duración o costo?

Registrar ejemplos reales, roles y tiempos; cinco a diez entrevistas
exploratorias pueden orientar el alcance, sin pretender
representatividad estadística.

# 8. Hipótesis de solución y alcance del MVP

Un asistente de incidencias recibe un aviso por voz o texto, solicita
datos faltantes, estructura el reporte, propone prioridad y responsable,
y lo deriva tras validación humana. El sistema conserva el estado y el
historial, facilita el seguimiento y permite escalar incidencias
pendientes según reglas explícitas.

Demostración sugerida: un operador reporta una excavadora detenida; el
agente identifica la ubicación, equipo y motivo, consulta el responsable
y prepara una incidencia; un supervisor valida y autoriza la derivación;
el responsable registra la respuesta y el supervisor verifica el cierre.
Para emergencias de seguridad deben mantenerse los protocolos inmediatos
existentes.

# 9. Alineación con criterios de evaluación

| **Criterio**           | **Enfoque de demostración**                                                                                                         |
|------------------------|-------------------------------------------------------------------------------------------------------------------------------------|
| Originalidad e impacto | Convertir avisos informales en acciones trazables y reducir la fricción de comunicación.                                            |
| Profundidad técnica    | Agente con consulta de información, preguntas, herramientas y estado persistente; validación humana antes de decisiones relevantes. |
| Valor de uso           | Reportar en pocos pasos y dar visibilidad al responsable sobre prioridades y pendientes.                                            |
| Viabilidad             | Un flujo de inicio a cierre, sin CCTV ni entrenamiento de modelos; datos y roles simulados cuando no existan datos reales.          |

# 10. Formulación para el pitch

En la construcción existe una brecha entre lo que sucede en terreno y lo
que la organización logra gestionar. Los avisos manuales, la dispersión
de información y la falta de seguimiento dificultan una respuesta
oportuna frente a incidencias que afectan productividad, logística y
seguridad. Nuestro desafío es transformar cada aviso en una acción
oportuna, medible y trazable.

# Alcance de la evidencia

Los estudios respaldan problemas generales de coordinación, comunicación
y disponibilidad de información. No prueban que la gestión manual de
avisos sea la causa principal en las obras objetivo ni cuantifican el
impacto de este prototipo. La hipótesis deberá validarse con el mentor,
usuarios de obra y, posteriormente, una prueba piloto.
