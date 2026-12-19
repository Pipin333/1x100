-- Migración 003: condiciones generales de seguridad, OGUC.
-- Ejecutar después de 20261219015400_normativa_oguc_borrador.sql; compatible con 20261219022000_normativa_oguc_incendios_borrador.sql.
-- Fuente: documento aportado OGUC DE LAS CONDICIONES GENERALES DE SEGURIDAD.docx.
-- Artículos 4.2.4, 4.2.10, 4.2.22 y 4.2.24; contraste BCN consolidada 2026-10-02.
-- Borradores hasta revisión profesional. No equivalen a certificación ni cubren toda la OGUC.
-- Verificar régimen temporal, destino, superficie, carga de diseño, etapa y demás normas aplicables.
BEGIN;
INSERT INTO normativa.reglas
(id,revision,fuente_id,articulo,categoria,objeto,metodo,aplica_si,requisito,evidencia_requerida)
VALUES
('OGUC-S01', 1, 'OGUC-2026-10-02', '4.2.4', 'seguridad_general', 'recinto', 'documental', 'Sector sujeto a determinación de carga de ocupación de diseño; uso y superficie pertinente confirmados.', 'Dividir superficie aplicable (m²) por factor m²/persona del destino. Asimilar destinos no listados a los previstos; revisar reglas de asientos, usos alternados y no simultáneos.', 'Uso, plano y superficie del sector; factor de tabla. No contar personas en foto como carga de diseño.'),
('OGUC-S02', 1, 'OGUC-2026-10-02', '4.2.4', 'seguridad_general', 'recinto_asientos_fijos', 'mixta', 'Local con asientos fijos; confirmar configuración completa.', 'Carga de ocupación conforme al número de asientos fijos.', 'Plano o conteo completo verificado; foto parcial no basta.'),
('OGUC-S03', 1, 'OGUC-2026-10-02', '4.2.4', 'seguridad_general', 'aposentaduria_corrida', 'medicion', 'Recinto con aposentaduría corrida.', 'Aplicar 0,45 m lineales por persona.', 'Medición de longitud útil y plano.'),
('OGUC-S04', 1, 'OGUC-2026-10-02', '4.2.4', 'seguridad_general', 'recinto', 'documental', 'Edificación con dos o más destinos, o usos alternados en el mismo sector.', 'Calcular por sector según destino; para usos alternados en un sector considerar carga más exigente.', 'Plano, superficie y destinos autorizados.'),
('OGUC-S05', 1, 'OGUC-2026-10-02', '4.2.4', 'seguridad_general', 'recinto', 'documental', 'Edificio no residencial ni oficinas, con número fijo de ocupantes y recintos de ocupación no simultánea.', 'Podrán descontarse dichos recintos de la carga aplicable a salidas comunes si se acredita la condición.', 'Programa de ocupación, aforo y revisión profesional.'),
('OGUC-S06', 1, 'OGUC-2026-10-02', '4.2.10', 'seguridad_general', 'escalera', 'medicion', 'Escalera que integra vía de evacuación; carga de ocupación del área servida confirmada; consultar reglas complementarias.', 'Cantidad y ancho mínimo por escalera según tabla estructurada; para >1000 personas revisar estudio adicional.', 'Carga de diseño del área servida, plano, conteo y medición del ancho.'),
('OGUC-S07', 1, 'OGUC-2026-10-02', '4.2.10', 'seguridad_general', 'escalera', 'documental', 'Edificio con carga de ocupación >1000 personas.', 'Adjuntar estudio de evacuación que determine escaleras adicionales, disposición y características, sobre las exigencias tabuladas.', 'Carga del edificio y estudio de evacuación.'),
('OGUC-S08', 1, 'OGUC-2026-10-02', '4.2.10', 'seguridad_general', 'escalera', 'documental', 'Se requieren dos o más escaleras de evacuación; considerar excepción de terraza para única vía accesible.', 'En cada piso: vías alternativas, independientes y aisladas.', 'Planos de evacuación y verificación de configuración.'),
('OGUC-S09', 1, 'OGUC-2026-10-02', '4.2.10', 'seguridad_general', 'escalera', 'documental', 'En un piso no hay acceso a dos o más escaleras como alternativas de evacuación, según supuesto de este artículo.', 'Única escalera accesible debe terminar en terraza de evacuación conforme al art. 4.2.15.', 'Plano y verificación de terraza; consultar art. 4.2.15 completo.'),
('OGUC-S10', 1, 'OGUC-2026-10-02', '4.2.10', 'seguridad_general', 'escalera', 'documental', 'Escaleras de evacuación contiguas.', 'Separación mediante muros con resistencia requerida por art. 4.3.3.', 'Plano y acreditación del muro; consultar tabla de resistencia al fuego.'),
('OGUC-S11', 1, 'OGUC-2026-10-02', '4.2.10', 'seguridad_general', 'escalera', 'medicion', 'Puertas de acceso de escaleras de evacuación contiguas en un mismo piso.', 'Separación entre puertas >=3 m.', 'Medición y plano de cada piso.'),
('OGUC-S12', 1, 'OGUC-2026-10-02', '4.2.22', 'seguridad_general', 'puerta_escape', 'visual', 'Puerta confirmada como salida de escape.', 'Reconocible como salida; sin materiales reflectantes o decoraciones que oculten su ubicación.', 'Foto frontal y contexto de recorrido; no afirmar ausencia si encuadre insuficiente.'),
('OGUC-S13', 1, 'OGUC-2026-10-02', '4.2.24', 'seguridad_general', 'puerta_escape', 'medicion', 'Puerta de escape; verificar también requisitos adicionales de accesibilidad y evacuación cuando procedan.', 'Ancho nominal de hoja >=0,85 m; para salida de escalera en piso de salida, >=0,90 m.', 'Medición de hoja (no del vano libre) y confirmación de función.'),
('OGUC-S14', 1, 'OGUC-2026-10-02', '4.2.24', 'seguridad_general', 'puerta_escape', 'medicion', 'Puerta de escape.', 'Alto >=2 m.', 'Medición directa.'),
('OGUC-S15', 1, 'OGUC-2026-10-02', '4.2.24', 'seguridad_general', 'puerta_escape', 'medicion', 'Puerta de escape con mecanismo de apertura o dispositivo antipánico.', 'Altura del mecanismo: 0,95 m.', 'Medición desde piso y confirmación del mecanismo.'),
('OGUC-S16', 1, 'OGUC-2026-10-02', '4.2.24', 'seguridad_general', 'puerta_escape', 'medicion', 'Puerta de escape; otras normas pueden exigir mayor ancho de paso.', 'Ancho libre de salida >=0,80 m.', 'Medición de paso libre con puerta abierta.'),
('OGUC-S17', 1, 'OGUC-2026-10-02', '4.2.24', 'seguridad_general', 'puerta_escape', 'medicion', 'Puerta o vano de escape.', 'Espesor horizontal de umbral <=0,60 m.', 'Medición horizontal de umbral; no confundir con altura.')
ON CONFLICT (id,revision) DO NOTHING;

CREATE TABLE IF NOT EXISTS normativa.factores_ocupacion (
    regla_id text NOT NULL,
    revision integer NOT NULL,
    codigo text NOT NULL,
    destino text NOT NULL,
    descripcion text NOT NULL,
    m2_por_persona numeric(8,2) NOT NULL CHECK (m2_por_persona > 0),
    PRIMARY KEY (regla_id,revision,codigo),
    FOREIGN KEY (regla_id,revision) REFERENCES normativa.reglas(id,revision)
);
INSERT INTO normativa.factores_ocupacion
(regla_id,revision,codigo,destino,descripcion,m2_por_persona)
VALUES
('OGUC-S01',1,'vivienda_60','vivienda','Unidad hasta 60 m²; superficie útil',15),
('OGUC-S01',1,'vivienda_60_140','vivienda','Unidad >60 y <=140 m²; superficie útil',20),
('OGUC-S01',1,'vivienda_140','vivienda','Unidad >140 m²; superficie útil',30),
('OGUC-S01',1,'oficina','oficinas','Superficie útil',10),
('OGUC-S01',1,'venta_niveles_-1_1_2','comercio_general','Sala de venta en niveles -1, 1 o 2',3),
('OGUC-S01',1,'venta_otros_pisos','comercio_general','Sala de venta otros pisos',5),
('OGUC-S01',1,'supermercado_publico','comercio_general','Área pública supermercado',3),
('OGUC-S01',1,'supermercado_trastienda','comercio_general','Trastienda supermercado',15),
('OGUC-S01',1,'mercado_publico','comercio_general','Mercado o feria: público',1),
('OGUC-S01',1,'mercado_puestos','comercio_general','Mercado o feria: puestos de venta',4),
('OGUC-S01',1,'mall_local_exterior','mall','Local comercial en nivel con acceso exterior',10),
('OGUC-S01',1,'mall_pasillo_exterior','mall','Pasillos entre locales en nivel con acceso exterior',5),
('OGUC-S01',1,'mall_local_otro','mall','Local comercial otros niveles',14),
('OGUC-S01',1,'mall_pasillo_otro','mall','Pasillos entre locales otros niveles',7),
('OGUC-S01',1,'mall_mesas','mall','Patio de comidas u otra área común con mesas',1),
('OGUC-S01',1,'educacion_auditorio','educacion','Salones o auditorios',0.5),
('OGUC-S01',1,'educacion_multiple','educacion','Sala de uso múltiple o casino',1),
('OGUC-S01',1,'educacion_clase','educacion','Salas de clase',1.5),
('OGUC-S01',1,'educacion_camarin_gimnasio','educacion','Camarines o gimnasios',4),
('OGUC-S01',1,'educacion_taller_laboratorio_biblioteca','educacion','Talleres, laboratorios o bibliotecas',5),
('OGUC-S01',1,'educacion_administracion','educacion','Oficinas administrativas',7),
('OGUC-S01',1,'educacion_cocina','educacion','Cocina',15),
('OGUC-S01',1,'hospital_ambulatorio','hospital_clinica','Servicios ambulatorios y diagnóstico',6),
('OGUC-S01',1,'hospital_habitaciones','hospital_clinica','Sector de habitaciones; superficie total',8),
('OGUC-S01',1,'hospital_administracion','hospital_clinica','Oficinas administrativas',10),
('OGUC-S01',1,'hospital_tratamiento','hospital_clinica','Tratamiento a pacientes internos',20),
('OGUC-S01',1,'consultorio_espera','consultorio_policlinico','Salas de espera',0.8),
('OGUC-S01',1,'consultorio_consulta','consultorio_policlinico','Consultas',3),
('OGUC-S01',1,'espectaculos_pie','otros','Área para espectadores de pie',0.25),
('OGUC-S01',1,'capilla_discoteca','otros','Capillas o discotecas',0.5),
('OGUC-S01',1,'reunion','otros','Salón de reuniones',0.8),
('OGUC-S01',1,'bar_cafeteria_pub','otros','Área de público en bares, cafeterías o pubs',1),
('OGUC-S01',1,'restaurante_juegos','otros','Comedor restaurante o salón de juegos',1.5),
('OGUC-S01',1,'exposicion','otros','Sala de exposición',3),
('OGUC-S01',1,'hogar_ninos','otros','Hogares de niños',3),
('OGUC-S01',1,'gimnasio_danza','otros','Gimnasio o academia de danza',4),
('OGUC-S01',1,'hogar_ancianos','otros','Hogares de ancianos',6),
('OGUC-S01',1,'estacionamiento','otros','Estacionamiento público o uso común; superficie total',16),
('OGUC-S01',1,'hotel','otros','Hotel; superficie total',18),
('OGUC-S01',1,'bodega_archivo','otros','Bodegas o archivos',40)
ON CONFLICT (regla_id,revision,codigo) DO NOTHING;

CREATE TABLE IF NOT EXISTS normativa.escaleras_evacuacion (
    regla_id text NOT NULL,
    revision integer NOT NULL,
    desde_personas integer NOT NULL CHECK (desde_personas >= 1),
    hasta_personas integer NOT NULL CHECK (hasta_personas >= desde_personas),
    cantidad_minima integer NOT NULL CHECK (cantidad_minima > 0),
    ancho_minimo_m numeric(4,2) NOT NULL CHECK (ancho_minimo_m > 0),
    PRIMARY KEY (regla_id,revision,desde_personas),
    FOREIGN KEY (regla_id,revision) REFERENCES normativa.reglas(id,revision)
);
INSERT INTO normativa.escaleras_evacuacion
(regla_id,revision,desde_personas,hasta_personas,cantidad_minima,ancho_minimo_m)
VALUES
('OGUC-S06',1,1,50,1,1.10),
('OGUC-S06',1,51,100,1,1.20),
('OGUC-S06',1,101,150,1,1.30),
('OGUC-S06',1,151,200,1,1.40),
('OGUC-S06',1,201,250,1,1.50),
('OGUC-S06',1,251,300,2,1.20),
('OGUC-S06',1,301,400,2,1.30),
('OGUC-S06',1,401,500,2,1.40),
('OGUC-S06',1,501,700,2,1.50),
('OGUC-S06',1,701,1000,2,1.60)
ON CONFLICT (regla_id,revision,desde_personas) DO NOTHING;

CREATE OR REPLACE VIEW normativa.factores_ocupacion_operativos AS
SELECT f.regla_id,f.revision,r.articulo,f.codigo,f.destino,f.descripcion,f.m2_por_persona
FROM normativa.factores_ocupacion f
JOIN normativa.reglas_operativas r ON (f.regla_id,f.revision)=(r.id,r.revision);

CREATE OR REPLACE VIEW normativa.escaleras_evacuacion_operativas AS
SELECT e.regla_id,e.revision,r.articulo,e.desde_personas,e.hasta_personas,e.cantidad_minima,e.ancho_minimo_m
FROM normativa.escaleras_evacuacion e
JOIN normativa.reglas_operativas r ON (e.regla_id,e.revision)=(r.id,r.revision);

COMMIT;

-- Ejemplos parametrizados (para psycopg, usar %s):
-- SELECT $1::numeric / m2_por_persona AS carga_calculada_sin_redondear
-- FROM normativa.factores_ocupacion_operativos WHERE codigo=$2;
-- El profesional confirma destino, área computable, excepciones y redondeo aplicable.
-- No confundir carga de ocupación de diseño con conteo de personas en la foto.
-- SELECT cantidad_minima, ancho_minimo_m FROM normativa.escaleras_evacuacion_operativas
-- WHERE $1::integer BETWEEN desde_personas AND hasta_personas;
-- Si carga >1000: no extrapolar; revisar regla OGUC-S07 y estudio.
-- Vista operativa devuelve datos solo si regla padre fue validada; para demo usar tablas base
-- con estado='borrador' y datos ficticios. No elevar borradores a producción sin revisión.
-- Si el elemento cumple múltiples funciones, consultar todas las reglas pertinentes.
