-- Migración 007: correcciones de observaciones de revisión (19-12-2026).
-- Ejecutar después de 20261219051200_normativa_oguc_ds50_accesibilidad_borrador.sql.
-- No edita migraciones ya aplicadas: corrige datos con UPDATE acotados y una revisión nueva.
-- Nada pasa a 'validada': todas las reglas siguen en borrador hasta revisión profesional.
BEGIN;

-- 1) RIC N°11 - Instalaciones Especiales: dictado el 30-12-2020 por Resolución Exenta
--    N° 33.877 de la SEC, en vigencia desde el 12-07-2021 (dato del dueño del producto).
--    La migración 004 había guardado la fecha de consulta (2026-12-19). El id de la fuente
--    se conserva porque lo referencian RIC-E01 a RIC-E03.
UPDATE normativa.fuentes
SET nombre = 'RIC N°11 - Instalaciones especiales (SEC, Res. Ex. N° 33.877 de 30-12-2020; vigente desde 12-07-2021)',
    version_referencia = DATE '2021-07-12'
WHERE id = 'RIC11-SEC-2026-12-19';

--    RIC N°04, portada oficial SEC. Se conserva el id de la fuente.
--    https://www.sec.cl/sitio-web/descargar/598/conductores-proteccion-puesta-a-tierra/31372/ric-n04-conductores-y-canalizaciones.pdf
--    RIC N°10 no cambia: su fecha sigue siendo la de consulta hasta confirmar su vigencia.
UPDATE normativa.fuentes
SET nombre = 'RIC N°04 - Conductores y canalizaciones (SEC, Res. Ex. N° 33.877 de 30-12-2020; vigente desde 12-07-2021)',
    version_referencia = DATE '2021-07-12'
WHERE id = 'RIC04-SEC-2026-12-19';

-- 2) OGUC-A21. El texto no permite deducir un intervalo de diámetro.
--    https://www.bcn.cl/leychile/navegar?idNorma=8201 (art. 4.1.7, numeral 6 c).
UPDATE normativa.reglas
SET estado = 'retirada'
WHERE id = 'OGUC-A21' AND revision = 1 AND estado = 'borrador';

INSERT INTO normativa.reglas
(id,revision,fuente_id,articulo,categoria,objeto,metodo,aplica_si,requisito,evidencia_requerida)
VALUES
('OGUC-A21', 2, 'OGUC-2026-10-02', '4.1.7 n.º 6 c)', 'accesibilidad', 'inodoro', 'medicion', 'Barras de apoyo del WC accesible bajo numeral 6 c).', 'Diámetro pendiente de interpretación profesional. Texto OGUC «tener un diámetro entre 3,5 cm y de un largo mínimo de 0,60 m». Barras antideslizantes a 0,75 m del piso terminado.', 'Medir diámetro, largo y altura; ficha/inspección de superficie; no inferir resistencia del anclaje desde foto.')
ON CONFLICT (id,revision) DO NOTHING;

-- 3) Tabla de resistencia al fuego (art. 4.3.3): el guion "-" de la tabla oficial se guarda
--    como NULL (celdas c-6, d-6 y d-7). Solo se documenta; los valores no cambian.
COMMENT ON COLUMN normativa.resistencia_fuego.clase_f IS
    'Clase de resistencia al fuego F (minutos). NULL = guion "-" de la tabla oficial del art. 4.3.3 OGUC (celdas c-6, d-6 y d-7): la tabla no indica clase. No certifica exención.';

COMMIT;
