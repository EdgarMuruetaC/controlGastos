from decimal import Decimal
from typing import Optional

from sqlalchemy import and_, func, or_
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
    Asume cuenta de DEBITO_EFECTIVO; para credito usar efecto_en_deuda.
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


def efecto_en_deuda(
    tipo: TipoMovimiento, monto: Decimal, es_destino: bool
) -> Decimal:
    """Variacion que un movimiento produce en la DEUDA de una tarjeta.

    En credito un GASTO suma deuda y un PAGO_TARJETA la reduce.
    """
    if es_destino:
        if tipo == TipoMovimiento.PAGO_TARJETA:
            return -monto
        return CERO
    if tipo == TipoMovimiento.GASTO:
        return monto
    return CERO


def efecto_segun_cuenta(
    cuenta: CuentaTarjeta,
    tipo: TipoMovimiento,
    monto: Decimal,
    es_destino: bool,
) -> Decimal:
    """Efecto del movimiento sobre el saldo o la deuda segun el tipo de cuenta."""
    if cuenta.tipo == TipoCuentaTarjeta.CREDITO:
        return efecto_en_deuda(tipo, monto, es_destino)
    return efecto_en_cuenta(tipo, monto, es_destino)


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


def saldo_resultante(db: Session, movimiento: Movimiento) -> Optional[Decimal]:
    """Saldo que dejo este movimiento en la cuenta que toco (S14).

    Se calcula como el saldo actual de la cuenta menos el efecto de todos
    los movimientos posteriores (misma fecha con id mayor, o fecha mayor).
    Para tarjetas de credito devuelve la deuda resultante.
    """
    cuenta_id = movimiento.cuenta_id
    if cuenta_id is None:
        return None
    cuenta = db.query(CuentaTarjeta).filter(CuentaTarjeta.id == cuenta_id).first()
    if cuenta is None:
        return None

    if cuenta.tipo == TipoCuentaTarjeta.CREDITO:
        actual = deuda_tarjeta(db, cuenta)
    else:
        actual = saldo_cuenta(db, cuenta)

    posteriores = (
        db.query(Movimiento)
        .filter(
            Movimiento.cuenta_id == cuenta_id,
            or_(
                Movimiento.fecha > movimiento.fecha,
                and_(
                    Movimiento.fecha == movimiento.fecha,
                    Movimiento.id > movimiento.id,
                ),
            ),
        )
        .all()
    )
    for posterior in posteriores:
        actual -= efecto_segun_cuenta(cuenta, posterior.tipo, posterior.monto, False)

    posteriores_destino = (
        db.query(Movimiento)
        .filter(
            Movimiento.cuenta_destino_id == cuenta_id,
            or_(
                Movimiento.fecha > movimiento.fecha,
                and_(
                    Movimiento.fecha == movimiento.fecha,
                    Movimiento.id > movimiento.id,
                ),
            ),
        )
        .all()
    )
    for posterior in posteriores_destino:
        actual -= efecto_segun_cuenta(cuenta, posterior.tipo, posterior.monto, True)

    return actual
