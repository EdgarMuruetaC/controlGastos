-- =====================================================================
-- controlGastos - Movimientos
-- =====================================================================
-- Este script SOLO crea la tabla propia del proyecto.
-- Es idempotente: usa IF NOT EXISTS, por lo que puede ejecutarse varias
-- veces sin error y sin tocar tablas ajenas a controlGastos.
--
-- NO elimina, NO altera y NO modifica ninguna tabla existente.
--
-- Uso:
--   psql "postgresql://usuario:password@host:5432/basedatos" -f 002_movimientos.sql
-- =====================================================================

BEGIN;

-- ---------------------------------------------------------------------
-- cg_movimientos
-- ---------------------------------------------------------------------
-- tipo:
--   GASTO         -> resta saldo de cuenta debito, o suma deuda de credito
--   INGRESO       -> suma saldo de cuenta debito
--   PAGO_TARJETA  -> resta saldo de cuenta origen y reduce deuda de la tarjeta
--   TRANSFERENCIA -> resta saldo de cuenta origen y suma saldo de cuenta destino
--
-- monto siempre positivo; el signo lo determina el tipo.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS cg_movimientos (
    id                SERIAL        PRIMARY KEY,
    fecha             DATE          NOT NULL,
    concepto          VARCHAR(200)  NOT NULL,
    tipo              VARCHAR(20)   NOT NULL,
    monto             NUMERIC(12,2) NOT NULL,
    categoria_id      INTEGER,
    subcategoria_id   INTEGER,
    cuenta_id         INTEGER,
    cuenta_destino_id INTEGER,
    notas             TEXT,
    creado_en         TIMESTAMP     NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_cg_movimientos_tipo
        CHECK (tipo IN ('GASTO', 'INGRESO', 'PAGO_TARJETA', 'TRANSFERENCIA')),
    CONSTRAINT ck_cg_movimientos_monto_positivo CHECK (monto > 0),
    CONSTRAINT fk_cg_movimientos_categoria
        FOREIGN KEY (categoria_id) REFERENCES cg_categorias (id) ON DELETE SET NULL,
    CONSTRAINT fk_cg_movimientos_subcategoria
        FOREIGN KEY (subcategoria_id) REFERENCES cg_subcategorias (id) ON DELETE SET NULL,
    CONSTRAINT fk_cg_movimientos_cuenta
        FOREIGN KEY (cuenta_id) REFERENCES cg_cuentas_tarjetas (id) ON DELETE SET NULL,
    CONSTRAINT fk_cg_movimientos_cuenta_destino
        FOREIGN KEY (cuenta_destino_id) REFERENCES cg_cuentas_tarjetas (id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS ix_cg_movimientos_id ON cg_movimientos (id);
CREATE INDEX IF NOT EXISTS ix_cg_movimientos_fecha ON cg_movimientos (fecha);
CREATE INDEX IF NOT EXISTS ix_cg_movimientos_tipo ON cg_movimientos (tipo);
CREATE INDEX IF NOT EXISTS ix_cg_movimientos_categoria_id ON cg_movimientos (categoria_id);
CREATE INDEX IF NOT EXISTS ix_cg_movimientos_cuenta_id ON cg_movimientos (cuenta_id);

COMMIT;
