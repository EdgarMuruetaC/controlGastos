from datetime import date
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models import TipoCategoria, TipoCuentaTarjeta, TipoMovimiento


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


class MovimientoBase(BaseModel):
    fecha: date
    concepto: str = Field(..., min_length=1, max_length=200)
    tipo: TipoMovimiento
    monto: Decimal = Field(..., gt=0)
    categoria_id: Optional[int] = None
    subcategoria_id: Optional[int] = None
    cuenta_id: Optional[int] = None
    cuenta_destino_id: Optional[int] = None
    notas: Optional[str] = None

    @field_validator("concepto")
    @classmethod
    def strip_concepto(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("El concepto no puede estar vacío.")
        return cleaned

    @model_validator(mode="after")
    def validate_por_tipo(self):
        if self.tipo == TipoMovimiento.PAGO_TARJETA:
            if self.cuenta_id is None or self.cuenta_destino_id is None:
                raise ValueError(
                    "Un pago de tarjeta requiere la cuenta de origen y la tarjeta de destino."
                )
        elif self.tipo == TipoMovimiento.TRANSFERENCIA:
            if self.cuenta_id is None or self.cuenta_destino_id is None:
                raise ValueError(
                    "Una transferencia requiere la cuenta de origen y la cuenta de destino."
                )
        if (
            self.cuenta_id is not None
            and self.cuenta_destino_id is not None
            and self.cuenta_id == self.cuenta_destino_id
        ):
            raise ValueError("La cuenta de origen y destino no pueden ser la misma.")
        return self


class MovimientoCreate(MovimientoBase):
    pass


class MovimientoUpdate(MovimientoBase):
    pass


class MovimientoRead(MovimientoBase):
    id: int
    # Saldo que dejo este movimiento en la cuenta que toco (S14).
    # Para cuentas de debito es el saldo; para tarjetas de credito es la deuda.
    saldo_resultante: Optional[Decimal] = None
    model_config = ConfigDict(from_attributes=True)


class DeudaTarjeta(BaseModel):
    cuenta_id: int
    nombre: str
    deuda: Decimal


class SaldoCuenta(BaseModel):
    cuenta_id: int
    nombre: str
    saldo: Decimal


class ResumenRead(BaseModel):
    deuda_total_tarjetas: Decimal
    deuda_por_tarjeta: List[DeudaTarjeta]
    saldo_por_cuenta: List[SaldoCuenta]
