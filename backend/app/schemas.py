from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models import TipoCategoria, TipoCuentaTarjeta


class SubcategoriaBase(BaseModel):
    categoria_id: int
    nombre: str = Field(..., min_length=1, max_length=120)
    activo: bool = True

    @field_validator("nombre")
    @classmethod
    def strip_nombre(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("El nombre de la subcategoría no puede estar vacío.")
        return cleaned


class SubcategoriaCreate(SubcategoriaBase):
    pass


class SubcategoriaUpdate(SubcategoriaBase):
    pass


class SubcategoriaRead(SubcategoriaBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


class CategoriaBase(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=120)
    tipo: TipoCategoria
    activo: bool = True

    @field_validator("nombre")
    @classmethod
    def strip_nombre(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("El nombre de la categoría no puede estar vacío.")
        return cleaned


class CategoriaCreate(CategoriaBase):
    pass


class CategoriaUpdate(CategoriaBase):
    pass


class CategoriaRead(CategoriaBase):
    id: int
    subcategorias: List[SubcategoriaRead] = []
    model_config = ConfigDict(from_attributes=True)


class CuentaTarjetaBase(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=120)
    tipo: TipoCuentaTarjeta
    saldo_inicial: Decimal = Field(default=Decimal("0.00"))
    limite_credito: Optional[Decimal] = None
    dia_corte: Optional[int] = Field(default=None, ge=1, le=31)
    dia_pago: Optional[int] = Field(default=None, ge=1, le=31)
    activo: bool = True

    @field_validator("nombre")
    @classmethod
    def strip_nombre(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("El nombre de la cuenta o tarjeta no puede estar vacío.")
        return cleaned

    @model_validator(mode="after")
    def validate_credit_vs_debit(self):
        if self.tipo == TipoCuentaTarjeta.CREDITO:
            if self.dia_corte is None or self.dia_pago is None:
                raise ValueError(
                    "Las tarjetas de crédito requieren día de corte (1-31) y día de pago (1-31)."
                )
            if self.limite_credito is None or self.limite_credito < Decimal("0"):
                raise ValueError(
                    "Las tarjetas de crédito requieren un límite de crédito válido (>= 0)."
                )
        else:
            self.dia_corte = None
            self.dia_pago = None
            self.limite_credito = None
        return self


class CuentaTarjetaCreate(CuentaTarjetaBase):
    pass


class CuentaTarjetaUpdate(CuentaTarjetaBase):
    pass


class CuentaTarjetaRead(CuentaTarjetaBase):
    id: int
    model_config = ConfigDict(from_attributes=True)
