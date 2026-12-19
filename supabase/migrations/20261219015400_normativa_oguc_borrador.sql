-- PostgreSQL: catálogo inicial OGUC para agente de inspección multimodal.
-- Ejecutar desde supabase/migrations con usuario autorizado; no exponer escritura al agente.
-- Fuente: Normativa OGUC.docx (extracto aportado); referencia BCN consolidada 2026-10-02.
-- Selección parcial, no catálogo exhaustivo ni certificación. Validar aplicación y versión
-- según permiso, destino, régimen transitorio y etapa de obra. Revisión profesional obligatoria.
-- Los registros son borradores: no sirven para inspecciones reales hasta validación.
BEGIN;

CREATE SCHEMA IF NOT EXISTS normativa;

CREATE TABLE IF NOT EXISTS normativa.fuentes (
    id text PRIMARY KEY,
    nombre text NOT NULL,
    version_referencia date NOT NULL,
    url text NOT NULL
);

CREATE TABLE IF NOT EXISTS normativa.reglas (
    id text NOT NULL,
    revision integer NOT NULL CHECK (revision > 0),
    fuente_id text NOT NULL REFERENCES normativa.fuentes(id),
    articulo text NOT NULL,
    categoria text NOT NULL,
    objeto text NOT NULL,
    metodo text NOT NULL CHECK (metodo IN ('visual','medicion','mixta','documental')),
    aplica_si text NOT NULL,
    requisito text NOT NULL,
    evidencia_requerida text NOT NULL,
    estado text NOT NULL DEFAULT 'borrador'
        CHECK (estado IN ('borrador','validada','retirada')),
    revisado_por text,
    revisado_en timestamptz,
    PRIMARY KEY (id, revision),
    CHECK (estado <> 'validada' OR (revisado_por IS NOT NULL AND revisado_en IS NOT NULL))
);

CREATE INDEX IF NOT EXISTS reglas_busqueda
    ON normativa.reglas (objeto, estado, categoria);
CREATE UNIQUE INDEX IF NOT EXISTS reglas_validada_unica
    ON normativa.reglas (id) WHERE estado = 'validada';

INSERT INTO normativa.fuentes (id,nombre,version_referencia,url)
VALUES ('OGUC-2026-10-02','DS 47 - Ordenanza General de Urbanismo y Construcciones','2026-10-02',
'https://www.bcn.cl/leychile/navegar?idNorma=8201&idVersion=2026-10-02')
ON CONFLICT (id) DO NOTHING;

INSERT INTO normativa.reglas
(id,revision,fuente_id,articulo,categoria,objeto,metodo,aplica_si,requisito,evidencia_requerida)
VALUES
('OGUC-H01', 1, 'OGUC-2026-10-02', '4.1.1', 'habitabilidad', 'recinto_habitable', 'medicion', 'Recinto habitable en vivienda, hospedaje, oficina o comercio; obra terminada; revisar excepciones bajo vigas, instalaciones y techos inclinados.', 'Altura piso a cielo >= 2,30 m.', 'Medición directa piso-cielo y confirmación del destino.'),
('OGUC-H02', 1, 'OGUC-2026-10-02', '4.1.1', 'habitabilidad', 'pasada_peatonal', 'medicion', 'Paso peatonal bajo viga o instalación horizontal, obra terminada; revisar exclusiones del artículo.', 'Altura libre >= 2 m.', 'Medición directa de altura libre.'),
('OGUC-H03', 1, 'OGUC-2026-10-02', '4.1.2', 'habitabilidad', 'ventana', 'mixta', 'Dormitorio habitable; confirmar destino, excepciones y condiciones de ventilación.', 'Ventana para aire y luz exterior; distancia libre perpendicular >= 1,50 m.', 'Foto de ventana, medición exterior y confirmación del recinto.'),
('OGUC-A01', 1, 'OGUC-2026-10-02', '4.1.7 n.º 1', 'accesibilidad', 'ruta_accesible', 'medicion', 'Tramo interior de ruta accesible en edificio sujeto al art. 4.1.7; confirmar ancho de evacuación exigido.', 'Ancho >= mayor entre 1,10 m y ancho de evacuación aplicable.', 'Medición y plano de evacuación.'),
('OGUC-A02', 1, 'OGUC-2026-10-02', '4.1.7 n.º 1', 'accesibilidad', 'ruta_accesible', 'medicion', 'Tramo interior de ruta accesible en edificio sujeto al art. 4.1.7.', 'Altura libre >= 2,10 m.', 'Medición directa.'),
('OGUC-A03', 1, 'OGUC-2026-10-02', '4.1.7 n.º 1', 'accesibilidad', 'pasillo', 'medicion', 'Pasillo de ruta accesible que conduce a recintos con atención al público.', 'Ancho >= 1,50 m.', 'Medición directa y confirmación de destino.'),
('OGUC-A04', 1, 'OGUC-2026-10-02', '4.1.7 n.º 1', 'accesibilidad', 'escalera', 'mixta', 'Piso que enfrenta escalera en edificio sujeto al art. 4.1.7.', 'Franja de contraste y textura diferenciada, o podotáctil; ancho >= 0,60 m.', 'Foto completa, inspección de textura y medición.'),
('OGUC-A05', 1, 'OGUC-2026-10-02', '4.1.7 n.º 1', 'accesibilidad', 'escalera', 'mixta', 'Área bajo escalera con altura libre inferior a 2,10 m.', 'Resguardo permanente que impida ingreso; altura >= 0,95 m.', 'Foto de acceso, confirmación de permanencia y medición.'),
('OGUC-A06', 1, 'OGUC-2026-10-02', '4.1.7 n.º 2', 'accesibilidad', 'rampa', 'mixta', 'Rampa de longitud > 1,50 m y pendiente >= 5%; confirmar que aplica art. 4.1.7.', 'Pasamanos continuos en ambos lados, a 0,70 y 0,95 m; prolongación mínima 0,20 m en ambos extremos.', 'Foto de ambos lados y extremos; medir longitud, pendiente, alturas y prolongaciones.'),
('OGUC-A07', 1, 'OGUC-2026-10-02', '4.1.7 n.º 2', 'accesibilidad', 'rampa', 'mixta', 'Rampa de longitud <= 1,50 m y pendiente >= 5%; confirmar aplicación.', 'Solera/resalte de borde >= 0,10 m o baranda >= 0,95 m.', 'Foto de bordes y mediciones.'),
('OGUC-A08', 1, 'OGUC-2026-10-02', '4.1.7 n.º 2', 'accesibilidad', 'rampa', 'medicion', 'Rampa de longitud entre 1,50 y 9 m y pendiente >= 5%; confirmar aplicación.', 'Pendiente máxima porcentual 12,8 - 0,5333*L, con L en metros; límite de 12%.', 'Longitud horizontal y desnivel medidos; calcular en backend.'),
('OGUC-A09', 1, 'OGUC-2026-10-02', '4.1.7 n.º 2', 'accesibilidad', 'rampa', 'mixta', 'Rampa que supera 9 m; pendiente >= 5%.', 'Fraccionar en tramos con descansos de largo >= 1,50 m y ancho igual al de la rampa.', 'Fotos, medidas y plano.'),
('OGUC-A10', 1, 'OGUC-2026-10-02', '4.1.7 n.º 4', 'accesibilidad', 'puerta_acceso', 'medicion', 'Puerta de ingreso a edificio sujeto al artículo, a unidad/recinto colectivo con atención al público, o puerta interior de acceso a unidad residencial colectiva.', 'Paso libre >= 0,90 m.', 'Medición del vano libre y clasificación de puerta.'),
('OGUC-A11', 1, 'OGUC-2026-10-02', '4.1.7 n.º 4', 'accesibilidad', 'puerta_giratoria', 'visual', 'Puerta giratoria de ingreso o interior en edificio sujeto al art. 4.1.7.', 'Debe existir puerta de abatir contigua; sus dimensiones se verifican aparte.', 'Foto amplia de la puerta giratoria y sus costados.'),
('OGUC-A12', 1, 'OGUC-2026-10-02', '4.1.7 n.º 5', 'accesibilidad', 'torniquete', 'mixta', 'Ingreso con control mediante barrera o torniquete en edificio sujeto al artículo.', 'Acceso alternativo con ancho >= 0,90 m; control a un costado de la ruta accesible.', 'Foto del acceso, plano y medición.'),
('OGUC-A13', 1, 'OGUC-2026-10-02', '4.1.7 n.º 6 a)', 'accesibilidad', 'bano_accesible', 'mixta', 'Servicio higiénico accesible sujeto al numeral 6; verificar área bajo lavamanos.', 'Espacio para giro de diámetro >= 1,50 m; el espacio bajo lavamanos puede contar si no hay impedimentos.', 'Fotos de recinto, medidas y disposición de artefactos.'),
('OGUC-A14', 1, 'OGUC-2026-10-02', '4.1.7 n.º 6 b)', 'accesibilidad', 'bano_accesible', 'medicion', 'Puerta del servicio higiénico accesible sujeto al numeral 6.', 'Vano >= 0,90 m y paso libre >= 0,80 m; si abre hacia dentro no invade el área de giro.', 'Mediciones y sentido de apertura.'),
('OGUC-A15', 1, 'OGUC-2026-10-02', '4.1.7 n.º 6 c)', 'accesibilidad', 'lavamanos', 'mixta', 'Lavamanos del baño accesible sujeto al numeral 6.', 'Altura 0,80 m y espacio libre bajo cubierta de 0,70 m para aproximación frontal.', 'Foto y medida desde piso terminado.'),
('OGUC-A16', 1, 'OGUC-2026-10-02', '4.1.7 n.º 6 c)', 'accesibilidad', 'griferia', 'visual', 'Lavamanos del baño accesible sujeto al numeral 6.', 'Accionamiento por palanca, presión o sensor.', 'Foto clara del mecanismo; prueba funcional si hay duda.'),
('OGUC-A17', 1, 'OGUC-2026-10-02', '4.1.7 n.º 6 c)', 'accesibilidad', 'inodoro', 'medicion', 'Inodoro de servicio higiénico accesible sujeto al numeral 6.', 'Espacio lateral de transferencia >= 0,80 x 1,20 m.', 'Mediciones de espacio lateral libre.'),
('OGUC-A18', 1, 'OGUC-2026-10-02', '4.1.7 n.º 6 c)', 'accesibilidad', 'inodoro', 'mixta', 'Inodoro junto a muro; confirmar posición y espacio de transferencia.', 'Barra fija del lado del muro y abatible del lado de transferencia; verificar dimensiones y otras condiciones en norma.', 'Foto de ambas barras, posición y comprobación manual del tipo; medidas adicionales.'),
('OGUC-A19', 1, 'OGUC-2026-10-02', '4.1.7 n.º 6 e)', 'accesibilidad', 'bano_accesible', 'visual', 'Servicio higiénico destinado a personas con discapacidad sujeto al numeral 6.', 'Identificación mediante Símbolo Internacional de Accesibilidad (SIA).', 'Foto completa de acceso y señalización.'),
('OGUC-T01', 1, 'OGUC-2026-10-02', '4.1.10', 'acondicionamiento_termico', 'envolvente_termica', 'documental', 'Proyecto sujeto a art. 4.1.10; confirmar destino, zona térmica, régimen temporal y excepciones.', 'Verificar exigencias térmicas aplicables y acreditación según el complejo constructivo; no concluir por fotografía.', 'Zona térmica, especificaciones, cálculos o ensayos aplicables; consultar tablas oficiales.')
ON CONFLICT (id,revision) DO NOTHING;

-- Mantener separado el catálogo aprobado de los borradores para demo.
CREATE OR REPLACE VIEW normativa.reglas_operativas AS
SELECT id,revision,articulo,categoria,objeto,metodo,aplica_si,requisito,evidencia_requerida,
       fuente_id
FROM normativa.reglas WHERE estado = 'validada';

COMMIT;

-- Consulta parametrizada para el backend (psycopg: %s en lugar de $1).
-- SELECT id, revision, articulo, metodo, aplica_si, requisito, evidencia_requerida
-- FROM normativa.reglas_operativas
-- WHERE objeto = ANY($1::text[])
-- ORDER BY id;
-- En demo con datos ficticios, consultar normativa.reglas con estado='borrador'.
-- No cambiar estado a validada sin revisión profesional y usuario autorizado.
-- Aprobación: registrar revisado_por y revisado_en junto con estado='validada'.
-- Toda evaluación debe conservar id + revision, evidencia, hallazgo preliminar,
-- estado humano y referencia de fuente. No estimar medidas desde foto sin calibración.
-- No interpretar 'compatible' como certificación de cumplimiento total.
-- Aplicar controles de acceso en backend; revisar permisos de BD según despliegue.
