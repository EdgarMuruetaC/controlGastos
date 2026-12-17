from datetime import date, datetime
from decimal import Decimal
from enum import Enum as PyEnum
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import relationship

from app.database import Base


class TipoCategoria(str, PyEnum):
    INGRESO = "INGRESO"
    EGRESO = "EGRESO"


class TipoCuentaTarjeta(str, PyEnum):
    DEBITO_EFECTIVO = "DEBITO_EFECTIVO"
    CREDITO = "CREDITO"


class TipoMovimiento(str, PyEnum):
    GASTO = "GASTO"
    INGRESO = "INGRESO"
    PAGO_TARJETA = "PAGO_TARJETA"
    TRANSFERENCIA = "TRANSFERENCIA"


class Categoria(Base):
    __tablename__ = "cg_categorias"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(120), nullable=False)
    tipo = Column(Enum(TipoCategoria, native_enum=False), nullable=False)
    activo = Column(Boolean, nullable=False, default=True)

    subcategorias = relationship(
        "Subcategoria",
        back_populates="categoria",
        cascade="all, delete-orphan",
        order_by="Subcategoria.nombre",
    )


class Subcategoria(Base):
    __tablename__ = "cg_subcategorias"

    id = Column(Integer, primary_key=True, index=True)
    categoria_id = Column(
        Integer,
        ForeignKey("cg_categorias.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    nombre = Column(String(120), nullable=False)
    activo = Column(Boolean, nullable=False, default=True)

    categoria = relationship("Categoria", back_populates="subcategorias")


class CuentaTarjeta(Base):
    __tablename__ = "cg_cuentas_tarjetas"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(120), nullable=False)
    tipo = Column(Enum(TipoCuentaTarjeta, native_enum=False), nullable=False)
    saldo_inicial = Column(Numeric(12, 2), nullable=False, default=0)
    limite_credito = Column(Numeric(12, 2), nullable=True)
    dia_corte = Column(Integer, nullable=True)
    dia_pago = Column(Integer, nullable=True)
    activo = Column(Boolean, nullable=False, default=True)


class Movimiento(Base):
    __tablename__ = "cg_movimientos"

    id = Column(Integer, primary_key=True, index=True)
    fecha = Column(Date, nullable=False, index=True)
    concepto = Column(String(200), nullable=False)
    tipo = Column(Enum(TipoMovimiento, native_enum=False), nullable=False, index=True)
    monto = Column(Numeric(12, 2), nullable=False)
    categoria_id = Column(
        Integer,
        ForeignKey("cg_categorias.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    subcategoria_id = Column(
        Integer,
        ForeignKey("cg_subcategorias.id", ondelete="SET NULL"),
        nullable=True,
    )
    cuenta_id = Column(
        Integer,
        ForeignKey("cg_cuentas_tarjetas.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    cuenta_destino_id = Column(
        Integer,
        ForeignKey("cg_cuentas_tarjetas.id", ondelete="SET NULL"),
        nullable=True,
    )
    notas = Column(Text, nullable=True)
    creado_en = Column(DateTime, nullable=False, server_default=func.now())

    categoria = relationship("Categoria")
    subcategoria = relationship("Subcategoria")
    cuenta = relationship("CuentaTarjeta", foreign_keys=[cuenta_id])
    cuenta_destino = relationship("CuentaTarjeta", foreign_keys=[cuenta_destino_id])
