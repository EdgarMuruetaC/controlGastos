-- =====================================================================
-- controlGastos - Esquema inicial: catalogos y cuentas/tarjetas
-- =====================================================================
-- Este script SOLO crea las tablas propias del proyecto.
-- Es idempotente: usa IF NOT EXISTS, por lo que puede ejecutarse varias
-- veces sin error y sin tocar tablas ajenas a controlGastos.
--
-- Las tablas llevan el prefijo cg_ para convivir sin choque con tablas
-- de otros sistemas que puedan existir en la misma base de datos.
--
-- NO elimina, NO altera y NO modifica ninguna tabla existente.
--
-- Uso:
--   psql "postgresql://usuario:password@host:5432/basedatos" -f 001_esquema_inicial.sql
-- =====================================================================

BEGIN;

-- ---------------------------------------------------------------------
-- cg_categorias
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS cg_categorias (
    id      SERIAL       PRIMARY KEY,
    nombre  VARCHAR(120) NOT NULL,
    tipo    VARCHAR(20)  NOT NULL,
    activo  BOOLEAN      NOT NULL DEFAULT TRUE,
    CONSTRAINT ck_cg_categorias_tipo CHECK (tipo IN ('INGRESO', 'EGRESO'))
);

CREATE INDEX IF NOT EXISTS ix_cg_categorias_id ON cg_categorias (id);

-- ---------------------------------------------------------------------
-- cg_subcategorias
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS cg_subcategorias (
    id           SERIAL       PRIMARY KEY,
    categoria_id INTEGER      NOT NULL,
    nombre       VARCHAR(120) NOT NULL,
    activo       BOOLEAN      NOT NULL DEFAULT TRUE,
    CONSTRAINT fk_cg_subcategorias_categoria
        FOREIGN KEY (categoria_id) REFERENCES cg_categorias (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS ix_cg_subcategorias_id ON cg_subcategorias (id);
CREATE INDEX IF NOT EXISTS ix_cg_subcategorias_categoria_id ON cg_subcategorias (categoria_id);

-- ---------------------------------------------------------------------
-- cg_cuentas_tarjetas
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS cg_cuentas_tarjetas (
    id             SERIAL        PRIMARY KEY,
    nombre         VARCHAR(120)  NOT NULL,
    tipo           VARCHAR(20)   NOT NULL,
    saldo_inicial  NUMERIC(12,2) NOT NULL DEFAULT 0,
    limite_credito NUMERIC(12,2),
    dia_corte      INTEGER,
    dia_pago       INTEGER,
    activo         BOOLEAN       NOT NULL DEFAULT TRUE,
    CONSTRAINT ck_cg_cuentas_tarjetas_tipo
        CHECK (tipo IN ('DEBITO_EFECTIVO', 'CREDITO'))
);

CREATE INDEX IF NOT EXISTS ix_cg_cuentas_tarjetas_id ON cg_cuentas_tarjetas (id);

COMMIT;
