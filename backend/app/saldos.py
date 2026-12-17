from decimal import Decimal
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import CuentaTarjeta, Movimiento, TipoCuentaTarjeta, TipoMovimiento

CERO = Decimal("0.00")


def _suma(db: Session, cuenta_id: int, tipo: TipoMovimiento) -> Decimal:
    total = (
        db.query(func.coalesce(func.sum(Movimiento.monto), 0))
        .filter(Movimiento.cuenta_id == cuenta_id, Movimiento.tipo == tipo)
        .scalar()
    )
    return Decimal(total or 0)


def _suma_destino(db: Session, cuenta_id: int, tipo: TipoMovimiento) -> Decimal:
    total = (
        db.query(func.coalesce(func.sum(Movimiento.monto), 0))
        .filter(
            Movimiento.cuenta_destino_id == cuenta_id,
            Movimiento.tipo == tipo,
        )
        .scalar()
    )
    return Decimal(total or 0)


def saldo_cuenta(db: Session, cuenta: CuentaTarjeta) -> Decimal:
    """Saldo de una cuenta de debito/efectivo.

    saldo_inicial + ingresos - gastos - pagos_tarjeta - transferencias_salientes
    + transferencias_entrantes
    """
    saldo = Decimal(cuenta.saldo_inicial or 0)
    saldo += _suma(db, cuenta.id, TipoMovimiento.INGRESO)
    saldo -= _suma(db, cuenta.id, TipoMovimiento.GASTO)
    saldo -= _suma(db, cuenta.id, TipoMovimiento.PAGO_TARJETA)
    saldo -= _suma(db, cuenta.id, TipoMovimiento.TRANSFERENCIA)
    saldo += _suma_destino(db, cuenta.id, TipoMovimiento.TRANSFERENCIA)
    return saldo


def deuda_tarjeta(db: Session, cuenta: CuentaTarjeta) -> Decimal:
    """Deuda de una tarjeta de credito.

    saldo_inicial + gastos - pagos_recibidos
    """
    deuda = Decimal(cuenta.saldo_inicial or 0)
    deuda += _suma(db, cuenta.id, TipoMovimiento.GASTO)
    deuda -= _suma_destino(db, cuenta.id, TipoMovimiento.PAGO_TARJETA)
    return deuda


def efecto_en_cuenta(
    tipo: TipoMovimiento, monto: Decimal, es_destino: bool
) -> Decimal:
    """Variacion que un movimiento produce en el saldo de una cuenta.

    Devuelve el delta a sumar al saldo actual de la cuenta indicada.
    """
    if es_destino:
        if tipo == TipoMovimiento.TRANSFERENCIA:
            return monto
        if tipo == TipoMovimiento.PAGO_TARJETA:
            return -monto
        return CERO
    if tipo == TipoMovimiento.INGRESO:
        return monto
    if tipo in (TipoMovimiento.GASTO, TipoMovimiento.PAGO_TARJETA, TipoMovimiento.TRANSFERENCIA):
        return -monto
    return CERO


def validar_saldo_suficiente(
    db: Session,
    cuenta: Optional[CuentaTarjeta],
    tipo: TipoMovimiento,
    monto: Decimal,
    es_destino: bool = False,
) -> None:
    """Lanza ValueError si el movimiento dejaria el saldo en negativo.

    Solo aplica a cuentas DEBITO_EFECTIVO. Las tarjetas de credito nunca
    bloquean (acumulan deuda).
    """
    if cuenta is None or cuenta.tipo != TipoCuentaTarjeta.DEBITO_EFECTIVO:
        return
    delta = efecto_en_cuenta(tipo, monto, es_destino)
    if delta >= CERO:
        return
    actual = saldo_cuenta(db, cuenta)
    resultante = actual + delta
    if resultante < CERO:
        raise ValueError(
            f"Saldo insuficiente en {cuenta.nombre}: disponible "
            f"{actual:.2f}, el movimiento requiere {abs(delta):.2f}."
        )
