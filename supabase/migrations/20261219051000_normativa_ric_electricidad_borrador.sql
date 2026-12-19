-- Migración 004: RIC eléctricos. Ejecutar después de 20261219015400_normativa_oguc_borrador.sql.
-- Versión de referencia: fecha de consulta SEC 2026-12-19, NO fecha de entrada en vigencia.
-- Síntesis del usuario contrastada con los pliegos oficiales publicados por SEC.
-- Aplicabilidad y versiones deben confirmarse para el proyecto. Todos los registros son borradores.
-- No clasificar automáticamente gravedad jurídica ni afirmar incumplimiento definitivo desde imagen.
-- No pedir al trabajador abrir cajas/tableros, tocar cables o medir junto a partes energizadas.
BEGIN;

INSERT INTO normativa.fuentes (id,nombre,version_referencia,url)
VALUES
('RIC11-SEC-2026-12-19','RIC N°11 - Instalaciones especiales (consulta SEC)','2026-12-19','https://www.sec.cl/sitio-web/wp-content/uploads/2021/01/RIC-N11-Instalaciones-Especiales.pdf'),
('RIC10-SEC-2026-12-19','RIC N°10 - Instalaciones de uso general (consulta SEC)','2026-12-19','https://www.sec.cl/sitio-web/wp-content/uploads/2021/01/RIC-N10-Instalaciones-de-uso-general.pdf'),
('RIC04-SEC-2026-12-19','RIC N°04 - Conductores y canalizaciones (consulta SEC)','2026-12-19','https://www.sec.cl/sitio-web/wp-content/uploads/2021/01/RIC-N04-Conductores-y-Canalizaciones.pdf')
ON CONFLICT (id) DO NOTHING;

INSERT INTO normativa.reglas
(id,revision,fuente_id,articulo,categoria,objeto,metodo,aplica_si,requisito,evidencia_requerida)
VALUES
('RIC-E01', 1, 'RIC11-SEC-2026-12-19', '6.4.1.1–6.4.1.3; 6.4.3', 'seguridad_electrica', 'enchufe_interruptor', 'mixta', 'Local sujeto a RIC11 sec. 6; baño/ducha/lavamanos y geometría confirmados.', 'Vol. 0: mecanismos no permitidos. Vol. 1 y 2: no permitir mecanismos estándar; revisar excepciones de tensión extra baja, afeitadoras (vol. 2) y tiradores aislantes. Vol. 2 se extiende 0,60 m desde límite de vol. 1 hasta 2,25 m de altura; lavamanos: 0,30 m lateral y hasta 0,30 m sobre él. Revisar ducha sin receptáculo, difusor, paredes, techo y figuras 6.6; no usar una distancia universal.', 'Foto amplia, distancias y alturas confirmadas sin exponerse a riesgo, identificación del aparato y circuito; validar con instalador autorizado.'),
('RIC-E02', 1, 'RIC11-SEC-2026-12-19', '6.4.3 tabla', 'seguridad_electrica', 'equipo_electrico_zona_humeda', 'documental', 'Equipo permitido ubicado en volumen eléctrico confirmado conforme a sec. 6.4.1.', 'Vol. 0: IPX7. Vol. 1/2: IPX4 en general; IPX2 sobre difusor fijo; IPX5 en baños comunes si hay chorros de limpieza (y equipo de hidromasaje en vol. 1). Vol. 3: IPX5 para baños comunes con chorros de limpieza. Revisar condiciones de tabla. Una tapa no acredita IP ni permite un enchufe prohibido por volumen.', 'Foto del equipo y etiqueta, ficha/certificación IP, volumen y método de limpieza; corroborar instalación y excepciones.'),
('RIC-E03', 1, 'RIC11-SEC-2026-12-19', '6.4.3 tabla, volumen 3', 'seguridad_electrica', 'enchufe_interruptor', 'documental', 'Mecanismos o enchufes permitidos en volumen 3 de local sujeto a sec. 6.', 'Acreditar protección según tabla: aislamiento mediante transformador, tensión extra baja o protección diferencial <=30 mA; para mecanismos en este último caso verificar automático bipolar.', 'Plano y documentación del circuito; verificación por instalador autorizado. No inferir protección diferencial de símbolos o tapas.'),
('RIC-E04', 1, 'RIC10-SEC-2026-12-19', '5.1.3.2', 'seguridad_electrica', 'tablero_electrico', 'visual', 'Tablero de instalación de alumbrado bajo RIC10, ubicación confirmada dentro de baño, dormitorio, lavadero, clóset no eléctrico o lugar de difícil acceso.', 'No ubicar tableros en los recintos y lugares enumerados en 5.1.3.2.', 'Foto del tablero cerrado y contexto del recinto; confirmar tipo de tablero y aplicación. No abrir tablero ni manipular conductores.'),
('RIC-E05', 1, 'RIC04-SEC-2026-12-19', '7.1.9; tabla 4.8', 'seguridad_electrica', 'canalizacion_electrica', 'mixta', 'Canalización eléctrica en ejecución o terminada; tipo de conductor/cable y método de montaje confirmados.', 'Método de instalación compatible con tabla 4.8 y condiciones externas. No asumir prohibición general de cables visibles o falta de tubería: existen otros métodos admitidos.', 'Imagen del recorrido, tipo/marcado del cable, sistema de soporte y especificación. Considerar etapa pre-cierre y método autorizado.'),
('RIC-E06', 1, 'RIC04-SEC-2026-12-19', '5.21', 'seguridad_electrica', 'caja_electrica', 'mixta', 'Caja eléctrica montada; etapa y soporte confirmados.', 'Caja rígidamente fijada a la superficie; en general, fijación a parte estructural para instalación oculta o visible.', 'Fotografía del montaje y comprobación por instalador; una foto no prueba rigidez.'),
('RIC-E07', 1, 'RIC04-SEC-2026-12-19', '5.22', 'seguridad_electrica', 'caja_electrica', 'visual', 'Caja que contiene conductores en instalación terminada/lista para inspección; en pre-cierre reportar condición pendiente sin declarar infracción automática.', 'Acceso a conductores solo al retirar tapa; la tapa debe poder retirarse sin romper terminaciones ni otra cubierta.', 'Foto exterior no invasiva y confirmación de etapa/estado; no abrir caja ni tocar cables.')
ON CONFLICT (id,revision) DO NOTHING;
COMMIT;

-- Ejemplo: buscar objetos vistos en baño; parámetros confirmados por profesional.
-- SELECT id,revision,fuente_id,articulo,metodo,aplica_si,requisito,evidencia_requerida
-- FROM normativa.reglas_operativas WHERE categoria='seguridad_electrica'
-- AND objeto = ANY($1::text[]);
-- La vista operativa excluye todos los borradores hasta revisión profesional.
-- Si hay peligro eléctrico inmediato, seguir protocolos de obra y avisar al responsable,
-- sin esperar el procesamiento del agente.
