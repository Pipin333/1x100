-- Migración 005: Reglamento de Instalaciones Domiciliarias de Agua Potable y Alcantarillado.
-- Ejecutar después de 20261219015400_normativa_oguc_borrador.sql.
-- Decreto 50 MOP, BCN: versión de referencia 2009-02-10.
-- Fuente oficial: https://www.bcn.cl/leychile/navegar?idNorma=207101
-- Texto consolidado de apoyo para los artículos técnicos: https://proyectosanitario.cl/ridda.pdf
-- Revisión profesional requerida; consultar vigencia, proyecto, NCh, SISS y fabricante.
-- Controles de aislación/pileta son condicionales al requisito aplicable, no obligaciones universales.
-- Foto/OCR solo constituye evidencia preliminar, nunca autorización de cierre o recepción.
BEGIN;
INSERT INTO normativa.fuentes (id,nombre,version_referencia,url)
VALUES ('RIDAA-2009-02-10','DS 50 MOP - Reglamento de Instalaciones Domiciliarias de Agua Potable y Alcantarillado','2009-02-10','https://www.bcn.cl/leychile/navegar?idNorma=207101')
ON CONFLICT (id) DO NOTHING;
INSERT INTO normativa.reglas
(id,revision,fuente_id,articulo,categoria,objeto,metodo,aplica_si,requisito,evidencia_requerida)
VALUES
('RIDAA-R01', 1, 'RIDAA-2009-02-10', '101; 102 a.b.', 'instalaciones_sanitarias', 'tuberia_agua_caliente', 'mixta', 'Tubería de agua caliente identificada; especificaciones aplicables exigen aislación o separación; confirmar etapa pre-cierre.', 'Comprobar aislación y separación conforme al proyecto, norma específica y fabricante. Ausencia de funda no constituye por sí sola infracción general del RIDAA.', 'Foto del tramo, identificación de servicio/material y especificación térmica aplicable.'),
('RIDAA-R02', 1, 'RIDAA-2009-02-10', '102 a.b.', 'instalaciones_sanitarias', 'tuberia_agua_potable', 'mixta', 'Tubería de agua potable a la vista o pre-cierre; confirmar estado de ejecución.', 'Fijación y uniones conforme al proyecto, normas chilenas, instrucciones SISS y fabricante; no imponer intervalo universal de abrazaderas.', 'Foto de soportes y trazado; material, diámetro, separación medida y especificaciones.'),
('RIDAA-R03', 1, 'RIDAA-2009-02-10', '103 a–e', 'instalaciones_sanitarias', 'manometro', 'mixta', 'Prueba hidráulica reglamentaria de instalación domiciliaria de agua potable en curso; tramo, cota y unidad del instrumento confirmados.', 'Presión mínima 10 kgf/cm² en punto de mayor cota (≈9,80665 bar; ≈142,23 psi); 10 minutos sin variación. Si se prueba por tramos, longitud mínima 20 m según condiciones del artículo; bomba/manómetro en extremo inferior. No confundir lectura instantánea o presión de servicio con resultado.', 'Fotos legibles del manómetro al inicio y fin, registro continuo o acta firmada, unidad/escala, cotas, identificación del tramo y calibración. No presurizar ni intervenir por instrucción del agente.'),
('RIDAA-R04', 1, 'RIDAA-2009-02-10', '88; 104 e.c.', 'instalaciones_sanitarias', 'tuberia_alcantarillado', 'mixta', 'Tubería que conduce materias fecales o grasosas, con sentido de descarga confirmado; revisar proyecto.', 'Pendiente de diseño 3–15%; hasta 1% mínimo en losas u otros casos justificados. Para unión domiciliaria: 3–33%, excepcionalmente mínimo 1% justificado. Verificar alineación y evitar depresiones.', 'Medición de desnivel y recorrido horizontal, plano, sentido de descarga y justificación de excepción; foto sin escala no certifica pendiente.'),
('RIDAA-R05', 1, 'RIDAA-2009-02-10', '104 e.a–e.c.', 'instalaciones_sanitarias', 'tuberia_alcantarillado', 'mixta', 'Descargas, ventilaciones o tuberías horizontales no enterradas; precisar montaje.', 'Descargas y ventilaciones apoyadas en base y sujetas por piso; horizontales bajo losas/vigas sostenidas mediante abrazaderas o ganchos metálicos; cerca del suelo mediante machones o soportes especiales. Confirmar pendientes y alineaciones.', 'Foto amplia de apoyos y juntas, plano y verificación de fijación; separación según especificaciones aplicables.'),
('RIDAA-R06', 1, 'RIDAA-2009-02-10', '92', 'instalaciones_sanitarias', 'registro_alcantarillado', 'mixta', 'Confluencia de ramales o cambio de dirección/pendiente en planta inferior; confirmar tipo de red.', 'Cámara de inspección; en tuberías a la vista puede admitirse registro hermético y accesible. Ángulo suplementario entre ejes lo menor posible y <=120° salvo caída o excepción justificada. No prohibir universalmente codos de 90°.', 'Foto de ramales y punto de inspección, geometría medida, planta y detalle de impermeabilidad/accesibilidad.'),
('RIDAA-R07', 1, 'RIDAA-2009-02-10', '90', 'instalaciones_sanitarias', 'registro_alcantarillado', 'mixta', 'Red domiciliaria de alcantarillado; acceso requerido para revisión y limpieza.', 'Proyectar tuberías accesibles para revisión y limpieza. Señalar registro bloqueado o acceso aparentemente insuficiente para inspección profesional.', 'Foto del registro y acceso, detalle de tabique/puerta de inspección y plano.'),
('RIDAA-R08', 1, 'RIDAA-2009-02-10', '93', 'instalaciones_sanitarias', 'columna_descarga', 'documental', 'Edificio de tres o más pisos en altura.', 'Registros en puntos necesarios para acceso y prueba; tuberías de descarga con registros mínimo cada dos pisos.', 'Planos por piso, inventario de registros y fotos de ubicación/accesos.'),
('RIDAA-R09', 1, 'RIDAA-2009-02-10', '89', 'instalaciones_sanitarias', 'sifon', 'mixta', 'Boca de admisión de alcantarillado, incluyendo artefactos sanitarios en terminación.', 'Cierre hidráulico o sifón con carga mínima 50 mm, o dispositivo equivalente que impida salida de gases. No asumir ausencia si el cierre está oculto/integrado.', 'Foto del desagüe, esquema o ficha del dispositivo, comprobación de cierre y medida por persona competente.'),
('RIDAA-R10', 1, 'RIDAA-2009-02-10', '101; 89', 'instalaciones_sanitarias', 'pileta_piso', 'mixta', 'Baño o recinto donde el proyecto o norma específica aplicable prescribe pileta de piso; confirmar requerimiento y estado de terminación.', 'Comprobar presencia y conexión de la pileta exigida; toda boca de admisión debe contar con cierre contra gases según art. 89. No afirmar obligación universal de pileta en baños comerciales solo por RIDAA.', 'Plano sanitario y requisito específico, foto del piso, conexión y verificación del cierre hidráulico.')
ON CONFLICT (id,revision) DO NOTHING;
COMMIT;

-- Ejemplo de consulta parametrizada con psycopg (%s):
-- SELECT id,revision,articulo,metodo,aplica_si,requisito,evidencia_requerida
-- FROM normativa.reglas_operativas WHERE categoria='instalaciones_sanitarias'
-- AND objeto = ANY(%s::text[]);
-- Reglas inicialmente borrador; en demo ficticia consultar tabla base con estado='borrador'.
-- El agente debe solicitar evidencia adicional y validación; no instruir pruebas presurizadas.
