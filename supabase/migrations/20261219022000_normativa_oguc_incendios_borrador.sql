-- Migración 002: protección contra incendios (OGUC).
-- Ejecutar después de 20261219015400_normativa_oguc_borrador.sql; agrega registros sin sustituir los anteriores.
-- Extracto aportado: OGUC PROTECCION INCENDIOS.docx, art. 4.3.3, 4.3.14 y 4.3.26.
-- Contraste BCN consolidada 2026-10-02; verificar aplicabilidad al proyecto y régimen temporal.
-- Tabla de resistencia: 36 combinaciones; NULL representa guion de la tabla, NO certifica exención.
-- Reglas nuevas quedan en borrador hasta revisión profesional; no son certificación.
BEGIN;

INSERT INTO normativa.reglas
(id,revision,fuente_id,articulo,categoria,objeto,metodo,aplica_si,requisito,evidencia_requerida)
VALUES
('OGUC-I01', 1, 'OGUC-2026-10-02', '4.3.3 tabla (1)', 'proteccion_incendios', 'muro_cortafuego', 'documental', 'Edificio sujeto a protección contra fuego, tipo a/b/c/d determinado según art. 4.3.4. Confirmar clasificación del edificio y función del muro.', 'Muro cortafuego: a: F-180; b: F-150; c: F-120; d: F-120. Si cumple varias funciones, aplicar la exigencia mayor; revisar excepciones.', 'Tipo de edificio, planos, especificaciones y acreditación de resistencia según art. 4.3.2; foto solo identifica elemento.'),
('OGUC-I02', 1, 'OGUC-2026-10-02', '4.3.3 tabla (2)', 'proteccion_incendios', 'muro_zona_vertical_seguridad', 'documental', 'Edificio sujeto a protección contra fuego, tipo a/b/c/d determinado según art. 4.3.4. Confirmar aplicación; art. 4.3.5 n.º 7: exigencia en edificios de 7 o más pisos.', 'Muro de zona vertical de seguridad o caja de escalera: a: F-120; b: F-120; c: F-90; d: F-60. Si cumple varias funciones, aplicar la exigencia mayor; revisar excepciones.', 'Tipo de edificio, planos, especificaciones y acreditación de resistencia según art. 4.3.2; foto solo identifica elemento.'),
('OGUC-I03', 1, 'OGUC-2026-10-02', '4.3.3 tabla (3)', 'proteccion_incendios', 'muro_caja_ascensor', 'documental', 'Edificio sujeto a protección contra fuego, tipo a/b/c/d determinado según art. 4.3.4. Confirmar aplicación; art. 4.3.5 n.º 8: caja cerrada por sus cuatro lados; puertas se revisan aparte.', 'Muro de caja de ascensor: a: F-120; b: F-90; c: F-60; d: F-60. Si cumple varias funciones, aplicar la exigencia mayor; revisar excepciones.', 'Tipo de edificio, planos, especificaciones y acreditación de resistencia según art. 4.3.2; foto solo identifica elemento.'),
('OGUC-I04', 1, 'OGUC-2026-10-02', '4.3.3 tabla (4)', 'proteccion_incendios', 'muro_divisorio_unidades', 'documental', 'Edificio sujeto a protección contra fuego, tipo a/b/c/d determinado según art. 4.3.4. Confirmar límite entre unidades y continuidad conforme al proyecto.', 'Muro divisorio entre unidades hasta cubierta: a: F-120; b: F-90; c: F-60; d: F-60. Si cumple varias funciones, aplicar la exigencia mayor; revisar excepciones.', 'Tipo de edificio, planos, especificaciones y acreditación de resistencia según art. 4.3.2; foto solo identifica elemento.'),
('OGUC-I05', 1, 'OGUC-2026-10-02', '4.3.3 tabla (5)', 'proteccion_incendios', 'soporte_vertical', 'documental', 'Edificio sujeto a protección contra fuego, tipo a/b/c/d determinado según art. 4.3.4. Confirmar función estructural, protección por otros elementos y excepciones del art. 4.3.5.', 'Elemento soportante vertical: a: F-120; b: F-90; c: F-60; d: F-30. Si cumple varias funciones, aplicar la exigencia mayor; revisar excepciones.', 'Tipo de edificio, planos, especificaciones y acreditación de resistencia según art. 4.3.2; foto solo identifica elemento.'),
('OGUC-I06', 1, 'OGUC-2026-10-02', '4.3.3 tabla (6)', 'proteccion_incendios', 'tabique', 'documental', 'Edificio sujeto a protección contra fuego, tipo a/b/c/d determinado según art. 4.3.4. Confirmar requisitos y excepciones de art. 4.3.5, especialmente n.os 10 y 11.', 'Muro no soportante o tabique: a: F-30; b: F-15; c: — (sin clase indicada en esta celda); d: — (sin clase indicada en esta celda). Si cumple varias funciones, aplicar la exigencia mayor; revisar excepciones.', 'Tipo de edificio, planos, especificaciones y acreditación de resistencia según art. 4.3.2; foto solo identifica elemento.'),
('OGUC-I07', 1, 'OGUC-2026-10-02', '4.3.3 tabla (7)', 'proteccion_incendios', 'escalera', 'documental', 'Edificio sujeto a protección contra fuego, tipo a/b/c/d determinado según art. 4.3.4. Confirmar excepciones art. 4.3.5, incluidas escaleras de hasta dos pisos dentro de una unidad.', 'Escalera: a: F-60; b: F-30; c: F-15; d: — (sin clase indicada en esta celda). Si cumple varias funciones, aplicar la exigencia mayor; revisar excepciones.', 'Tipo de edificio, planos, especificaciones y acreditación de resistencia según art. 4.3.2; foto solo identifica elemento.'),
('OGUC-I08', 1, 'OGUC-2026-10-02', '4.3.3 tabla (8)', 'proteccion_incendios', 'soporte_horizontal', 'documental', 'Edificio sujeto a protección contra fuego, tipo a/b/c/d determinado según art. 4.3.4. Confirmar función estructural, protección interpuesta y excepciones del art. 4.3.5.', 'Elemento soportante horizontal: a: F-120; b: F-90; c: F-60; d: F-30. Si cumple varias funciones, aplicar la exigencia mayor; revisar excepciones.', 'Tipo de edificio, planos, especificaciones y acreditación de resistencia según art. 4.3.2; foto solo identifica elemento.'),
('OGUC-I09', 1, 'OGUC-2026-10-02', '4.3.3 tabla (9)', 'proteccion_incendios', 'techumbre', 'documental', 'Edificio sujeto a protección contra fuego, tipo a/b/c/d determinado según art. 4.3.4. Confirmar configuración y excepciones del art. 4.3.5, en particular n.º 6.', 'Techumbre incluido cielo falso: a: F-60; b: F-60; c: F-30; d: F-15. Si cumple varias funciones, aplicar la exigencia mayor; revisar excepciones.', 'Tipo de edificio, planos, especificaciones y acreditación de resistencia según art. 4.3.2; foto solo identifica elemento.'),
('OGUC-I10', 1, 'OGUC-2026-10-02', '4.3.14', 'proteccion_incendios', 'muro_cortafuego', 'mixta', 'Muro cortafuego sin solución alternativa que acredite resistencia mínima de art. 4.3.3.', 'Prolongación sobre cubierta del techo más alto >= 0,50 m.', 'Fotos, medición desde cubierta y revisión de alternativa técnica.'),
('OGUC-I11', 1, 'OGUC-2026-10-02', '4.3.14', 'proteccion_incendios', 'muro_cortafuego', 'mixta', 'Muro cortafuego con saledizos, aleros u otros elementos combustibles, sin alternativa acreditada.', 'Proyección hacia delante de dichos elementos >= 0,20 m.', 'Foto lateral, medición, materialidad y revisión de alternativa técnica.'),
('OGUC-I12', 1, 'OGUC-2026-10-02', '4.3.14', 'proteccion_incendios', 'muro_cortafuego', 'mixta', 'Elemento que atraviesa muro cortafuego o material empotrado; ductos de instalaciones se revisan por regla separada.', 'No reducir resistencia del muro por debajo de clase exigida según art. 4.3.3.', 'Foto de penetración, detalle constructivo y acreditación del conjunto.'),
('OGUC-I13', 1, 'OGUC-2026-10-02', '4.3.14', 'proteccion_incendios', 'ducto', 'documental', 'Ducto de instalaciones que atraviesa muro cortafuego.', 'Resistencia al fuego del ducto >= mitad de la resistencia exigida al elemento atravesado.', 'Identificación del muro y clase exigida; ficha/acreditación del ducto.'),
('OGUC-I14', 1, 'OGUC-2026-10-02', '4.3.14', 'proteccion_incendios', 'muro_cortafuego', 'mixta', 'Vano en muro cortafuego.', 'Vano permitido solo para continuidad de circulación horizontal y con cierre resistente al fuego conforme a este artículo.', 'Foto completa del vano, uso, plano y tipo de cierre.'),
('OGUC-I15', 1, 'OGUC-2026-10-02', '4.3.14', 'proteccion_incendios', 'puerta_cortafuego', 'documental', 'Cierre de vano destinado a continuidad de circulación horizontal en muro cortafuego.', 'Clase de resistencia al fuego mínima F-60.', 'Certificación del sistema de cierre y especificación de instalación; una foto de la etiqueta es solo indicio.'),
('OGUC-I16', 1, 'OGUC-2026-10-02', '4.3.14', 'proteccion_incendios', 'puerta_cortafuego', 'mixta', 'Cierre de vano en muro cortafuego.', 'Cierre automático en incendio, apertura manual fácil y cierre automático posterior.', 'Foto del dispositivo y verificación funcional segura por personal competente, según protocolo.'),
('OGUC-I17', 1, 'OGUC-2026-10-02', '4.3.14', 'proteccion_incendios', 'ducto', 'mixta', 'Ducto que atraviesa muro cortafuego.', 'Dispositivo que impida propagación por ducto y se accione automáticamente en siniestro.', 'Foto de dispositivo si visible, especificación y prueba funcional por especialista.'),
('OGUC-I18', 1, 'OGUC-2026-10-02', '4.3.26', 'proteccion_incendios', 'edificio', 'documental', 'Evaluación de eventual exención de protección contra fuego; no aplicarla sin revisión profesional.', 'Condiciones acumulativas: elementos no combustibles; 1 piso; ocupación <100; carga combustible media <250 MJ/m² en todos los recintos; solo adultos autovalentes; equipamiento; distancia a deslindes >=4 m. Con protección activa puede aumentar 1 piso y 50% de ocupación; mantener demás condiciones.', 'Planos, destino, aforo, cálculo de carga combustible, materialidad, deslindes y acreditación de protección activa si corresponde. No inferir de imágenes.')
ON CONFLICT (id,revision) DO NOTHING;

-- Valores estructurados para filtrar por tipo de edificio en lugar de enviar los 4 al LLM.
CREATE TABLE IF NOT EXISTS normativa.resistencia_fuego (
    regla_id text NOT NULL,
    revision integer NOT NULL,
    tipo_edificio char(1) NOT NULL CHECK (tipo_edificio IN ('a','b','c','d')),
    clase_f integer CHECK (clase_f > 0),
    PRIMARY KEY (regla_id, revision, tipo_edificio),
    FOREIGN KEY (regla_id,revision) REFERENCES normativa.reglas(id,revision)
);

INSERT INTO normativa.resistencia_fuego
(regla_id,revision,tipo_edificio,clase_f)
VALUES
('OGUC-I01', 1, 'a', 180),
('OGUC-I02', 1, 'a', 120),
('OGUC-I03', 1, 'a', 120),
('OGUC-I04', 1, 'a', 120),
('OGUC-I05', 1, 'a', 120),
('OGUC-I06', 1, 'a', 30),
('OGUC-I07', 1, 'a', 60),
('OGUC-I08', 1, 'a', 120),
('OGUC-I09', 1, 'a', 60),
('OGUC-I01', 1, 'b', 150),
('OGUC-I02', 1, 'b', 120),
('OGUC-I03', 1, 'b', 90),
('OGUC-I04', 1, 'b', 90),
('OGUC-I05', 1, 'b', 90),
('OGUC-I06', 1, 'b', 15),
('OGUC-I07', 1, 'b', 30),
('OGUC-I08', 1, 'b', 90),
('OGUC-I09', 1, 'b', 60),
('OGUC-I01', 1, 'c', 120),
('OGUC-I02', 1, 'c', 90),
('OGUC-I03', 1, 'c', 60),
('OGUC-I04', 1, 'c', 60),
('OGUC-I05', 1, 'c', 60),
('OGUC-I06', 1, 'c', NULL),
('OGUC-I07', 1, 'c', 15),
('OGUC-I08', 1, 'c', 60),
('OGUC-I09', 1, 'c', 30),
('OGUC-I01', 1, 'd', 120),
('OGUC-I02', 1, 'd', 60),
('OGUC-I03', 1, 'd', 60),
('OGUC-I04', 1, 'd', 60),
('OGUC-I05', 1, 'd', 30),
('OGUC-I06', 1, 'd', NULL),
('OGUC-I07', 1, 'd', NULL),
('OGUC-I08', 1, 'd', 30),
('OGUC-I09', 1, 'd', 15)
ON CONFLICT (regla_id,revision,tipo_edificio) DO NOTHING;

-- Solo parámetros cuyas reglas han sido aprobadas por un profesional.
CREATE OR REPLACE VIEW normativa.resistencia_fuego_operativa AS
SELECT r.id, r.revision, r.articulo, r.objeto, r.aplica_si,
       f.tipo_edificio, f.clase_f, r.evidencia_requerida
FROM normativa.reglas_operativas r
JOIN normativa.resistencia_fuego f
ON (r.id,r.revision) = (f.regla_id,f.revision);

COMMIT;

-- Ejemplo: tipo de edificio previamente confirmado por profesional.
-- SELECT id, revision, articulo, objeto, clase_f, aplica_si, evidencia_requerida
-- FROM normativa.resistencia_fuego_operativa
-- WHERE objeto = 'muro_cortafuego' AND tipo_edificio = 'b';
-- Para demostración ficticia, consultar tablas base con estado='borrador'.
-- Si clase_f es NULL: consultar el resto de normas y funciones del elemento.
-- La clase aplicable no debe inferirse de una foto. Si cumple varias funciones,
-- confirmar todas y usar el máximo de las clases aplicables.
-- Un hallazgo por foto no acredita resistencia, materialidad ni operación funcional.
-- No sustituye protocolos de emergencia ni inspección por especialista.
