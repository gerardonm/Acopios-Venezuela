-- ============================================================
-- Sistema de Trazabilidad y Control de Insumos
-- Centros de Acopio – Respuesta a Crisis Venezuela
-- Ejecutar este script en el SQL Editor de Supabase
-- ============================================================

-- 1. Tabla de centros de acopio
CREATE TABLE IF NOT EXISTS centros_acopio (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre      TEXT NOT NULL,
    ubicacion   TEXT,                       -- dirección o referencia textual
    lat         DOUBLE PRECISION NOT NULL,  -- latitud  (para el mapa)
    lon         DOUBLE PRECISION NOT NULL,  -- longitud (para el mapa)
    encargado   TEXT,                       -- Nombre de la persona a cargo
    contacto    TEXT,                       -- Número de WhatsApp (ej. 584141234567)
    creado_en   TIMESTAMPTZ DEFAULT NOW()
);

-- 2. Tabla de necesidades / insumos por centro
CREATE TABLE IF NOT EXISTS insumos_necesidades (
    id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    centro_id               BIGINT NOT NULL REFERENCES centros_acopio(id) ON DELETE CASCADE,
    categoria_insumo        TEXT NOT NULL,
    nivel_urgencia_semaforo TEXT NOT NULL DEFAULT 'rojo'
        CHECK (nivel_urgencia_semaforo IN ('rojo', 'amarillo', 'verde')),
    ultima_actualizacion    TIMESTAMPTZ DEFAULT NOW(),

    -- Un centro solo puede tener una fila por categoría de insumo
    UNIQUE (centro_id, categoria_insumo)
);

-- 3. Índice para consultas frecuentes por centro
CREATE INDEX IF NOT EXISTS idx_insumos_centro
    ON insumos_necesidades (centro_id);

-- 4. Datos iniciales de ejemplo (opcional – eliminar en producción)
INSERT INTO centros_acopio (nombre, ubicacion, lat, lon, encargado, contacto) VALUES
    ('Refugio Escuela Bolívar',   'Av. Principal, Caracas',   10.4806, -66.9036, 'María González', '584141234567'),
    ('Centro Comunitario Miranda', 'Calle 5, Los Teques',     10.3457, -67.0408, 'Pedro Pérez', '584129876543'),
    ('Iglesia San José',           'Sector Centro, La Guaira', 10.6015, -66.9333, 'Hermana Rosa', '584245558899');

INSERT INTO insumos_necesidades (centro_id, categoria_insumo, nivel_urgencia_semaforo) VALUES
    (1, 'Agua',      'rojo'),
    (1, 'Alimentos', 'amarillo'),
    (1, 'Medicinas', 'rojo'),
    (2, 'Agua',      'verde'),
    (2, 'Ropa',      'amarillo'),
    (2, 'Higiene',   'rojo'),
    (3, 'Alimentos', 'rojo'),
    (3, 'Cobijas',   'amarillo');
