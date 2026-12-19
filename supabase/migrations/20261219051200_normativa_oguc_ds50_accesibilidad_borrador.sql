-- Migración 006: complemento de accesibilidad universal - DS 50 MINVU (modificación OGUC).
-- No confundir DS 50 MINVU (2015, publicado 04-03-2016) con DS 50 MOP (RIDAA).
-- Referencia: OGUC consolidada al 2026-10-02, artículo 4.1.7 numeral 6.
-- https://www.bcn.cl/leychile/navegar?idNorma=8201&idVersion=2026-10-02
-- https://www.bcn.cl/leychile/navegar?idNorma=1088117
-- Ejecutar después de 20261219015400_normativa_oguc_borrador.sql. Reutiliza reglas OGUC-A13 a A19.
-- No sobrescribe ni duplica reglas anteriores. Refuerzos pre-cierre son control de proyecto.
-- Todas las reglas nuevas son borradores; validar profesionalmente antes de uso.
BEGIN;
INSERT INTO normativa.reglas
(id,revision,fuente_id,articulo,categoria,objeto,metodo,aplica_si,requisito,evidencia_requerida)
VALUES
('OGUC-A20', 1, 'OGUC-2026-10-02', '4.1.7 n.º 6 c)', 'accesibilidad', 'inodoro', 'mixta', 'Baño accesible con transferencia lateral a ambos costados del inodoro.', 'Ambos apoyos deben ser abatibles; dimensiones, ubicación y altura según numeral 6 c).', 'Foto de ambos lados y plano; confirmar tipo de apoyo y espacios de transferencia.'),
('OGUC-A21', 1, 'OGUC-2026-10-02', '4.1.7 n.º 6 c)', 'accesibilidad', 'inodoro', 'medicion', 'Barras de apoyo del WC accesible bajo numeral 6 c).', 'Longitud mínima 0,60 m; ubicación vertical a 0,75 m del piso terminado; superficie antideslizante. El texto BCN presenta incompleto el rango superior de diámetro: consultar fuente normativa antes de validarlo.', 'Medir largo y altura, ficha/inspección de superficie; no inferir resistencia del anclaje desde foto.'),
('OGUC-A22', 1, 'OGUC-2026-10-02', '4.1.7 n.º 6 c)', 'accesibilidad', 'inodoro', 'medicion', 'Inodoro accesible junto a muro y con transferencia lateral; corroborar distribución.', 'Eje longitudinal del inodoro a 0,40 m del muro; barra abatible del lado de transferencia a 0,40 m del eje.', 'Medición directa y plano de distribución.'),
('OGUC-A23', 1, 'OGUC-2026-10-02', '4.1.7 n.º 6 b)', 'accesibilidad', 'bano_accesible', 'mixta', 'Puerta de baño accesible sujeto al numeral 6. Aplicar también OGUC-A14 para dimensiones y giro.', 'Preferencia de apertura hacia exterior. Apertura interior admisible si no interfiere con giro; corredera solo en casos fundados o recinto incluido en otro con servicios higiénicos.', 'Foto de puerta abierta y cerrada, plano de giro y justificación de corredera si corresponde.'),
('OGUC-A24', 1, 'OGUC-2026-10-02', '4.1.7 n.º 6 c)', 'accesibilidad', 'griferia', 'medicion', 'Grifería del lavamanos accesible sujeto al numeral 6. Aplicar también OGUC-A16 para tipo.', 'Distancia desde borde del artefacto hasta grifería <=0,45 m.', 'Medición directa con referencias confirmadas.'),
('OGUC-A25', 1, 'OGUC-2026-10-02', '4.1.7 n.º 6 c)', 'accesibilidad', 'espejo', 'medicion', 'Espejo del lavamanos de baño accesible sujeto al numeral 6.', 'Distancia vertical desde punto más alto del lavamanos o cubierta hasta borde inferior del espejo <=0,03 m. No usar regla universal de 1 m desde suelo ni inclinación de 10 grados.', 'Medición directa vertical y foto del encuentro.'),
('OGUC-A26', 1, 'OGUC-2026-10-02', '4.1.7 n.º 6 c)', 'accesibilidad', 'accesorio_bano', 'mixta', 'Jabonera, toallero, dispensador, secador, repisa u otro accesorio de baño accesible; accesorios específicos del inodoro tienen regla separada.', 'Altura máxima 1,20 m desde piso terminado y sin obstruir circulación, giro ni transferencia.', 'Foto del recinto, altura medida y comprobación del espacio de maniobra.'),
('OGUC-A27', 1, 'OGUC-2026-10-02', '4.1.7 n.º 6 c)', 'accesibilidad', 'inodoro', 'medicion', 'Accesorios propios del inodoro en baño accesible.', 'Altura desde piso terminado de 0,40 a 0,80 m.', 'Foto del accesorio y medida desde piso terminado.'),
('OGUC-A28', 1, 'OGUC-2026-10-02', '4.1.7 n.º 6 c) + detalle de proyecto', 'accesibilidad', 'refuerzo_tabique', 'mixta', 'Pre-cierre de tabique destinado a recibir barras de apoyo; solo evaluar solución estructural especificada por proyectista/fabricante.', 'Verificar que existan los anclajes/refuerzos requeridos por diseño y que su posición permita instalar las barras conforme a norma. No declarar infracción OGUC por ausencia de placa de madera/metal ni aplicar rango genérico 75–85 cm.', 'Foto antes de cerrar, detalle de anclajes, cotas y especificación; validación de profesional responsable antes del cierre.')
ON CONFLICT (id,revision) DO NOTHING;
COMMIT;

-- Consultar el conjunto pertinente: bano_accesible, inodoro, lavamanos, griferia,
-- espejo, accesorio_bano y refuerzo_tabique según escena.
-- Las reglas A13/A14/A15/A16/A17/A18/A19 existentes conservan giro, puerta,
-- altura/espacio bajo lavamanos, tipo de grifería, transferencia, barras y señalización.
-- No certificar resistencia estructural, medidas o aprobación de cierre mediante fotografía.
