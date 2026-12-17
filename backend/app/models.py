from enum import Enum as PyEnum
from sqlalchemy import Boolean, Column, Enum, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import relationship

from app.database import Base


class TipoCategoria(str, PyEnum):
    INGRESO = "INGRESO"
    EGRESO = "EGRESO"


class TipoCuentaTarjeta(str, PyEnum):
    DEBITO_EFECTIVO = "DEBITO_EFECTIVO"
    CREDITO = "CREDITO"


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
