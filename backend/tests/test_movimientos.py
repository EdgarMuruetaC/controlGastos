from decimal import Decimal
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def _crear_debito(client, nombre="Bancoppel", saldo="1000.00"):
    res = client.post(
        "/api/cuentas-tarjetas",
        json={
            "nombre": nombre,
            "tipo": "DEBITO_EFECTIVO",
            "saldo_inicial": saldo,
            "activo": True,
        },
    )
    assert res.status_code == 201
    return res.json()


def _crear_credito(client, nombre="Visa", limite="50000.00"):
    res = client.post(
        "/api/cuentas-tarjetas",
        json={
            "nombre": nombre,
            "tipo": "CREDITO",
            "saldo_inicial": 0,
            "limite_credito": limite,
            "dia_corte": 15,
            "dia_pago": 5,
            "activo": True,
        },
    )
    assert res.status_code == 201
    return res.json()


def test_gasto_debito_resta_saldo(client):
    """S3: un GASTO en debito resta del saldo."""
    cuenta = _crear_debito(client, saldo="1000.00")
    res = client.post(
        "/api/movimientos",
        json={
            "fecha": "2027-01-05",
            "concepto": "Mandado",
            "tipo": "GASTO",
            "monto": "250.00",
            "cuenta_id": cuenta["id"],
        },
    )
    assert res.status_code == 201
    assert Decimal(res.json()["monto"]) == Decimal("250.00")

    resumen = client.get("/api/resumen").json()
    saldos = {s["cuenta_id"]: Decimal(s["saldo"]) for s in resumen["saldo_por_cuenta"]}
    assert saldos[cuenta["id"]] == Decimal("750.00")


def test_ingreso_debito_suma_saldo(client):
    """S3: un INGRESO en debito suma al saldo."""
    cuenta = _crear_debito(client, saldo="1000.00")
    res = client.post(
        "/api/movimientos",
        json={
            "fecha": "2027-01-05",
            "concepto": "Sueldo",
            "tipo": "INGRESO",
            "monto": "500.00",
            "cuenta_id": cuenta["id"],
        },
    )
    assert res.status_code == 201
    resumen = client.get("/api/resumen").json()
    saldos = {s["cuenta_id"]: Decimal(s["saldo"]) for s in resumen["saldo_por_cuenta"]}
    assert saldos[cuenta["id"]] == Decimal("1500.00")


def test_gasto_debito_saldo_insuficiente_bloquea(client):
    """S4: debito bloquea si el saldo quedaria negativo y no graba nada."""
    cuenta = _crear_debito(client, nombre="Bancoppel", saldo="500.00")
    res = client.post(
        "/api/movimientos",
        json={
            "fecha": "2027-01-06",
            "concepto": "Compra grande",
            "tipo": "GASTO",
            "monto": "800.00",
            "cuenta_id": cuenta["id"],
        },
    )
    assert res.status_code == 422
    detalle = res.json()["detail"]
    assert "Saldo insuficiente" in detalle
    assert "Bancoppel" in detalle
    assert "500.00" in detalle
    assert "800.00" in detalle

    # No se grabo nada y el saldo no cambio.
    assert client.get("/api/movimientos").json() == []
    resumen = client.get("/api/resumen").json()
    saldos = {s["cuenta_id"]: Decimal(s["saldo"]) for s in resumen["saldo_por_cuenta"]}
    assert saldos[cuenta["id"]] == Decimal("500.00")


def test_gasto_debito_saldo_exacto_se_permite(client):
    """S4: dejar el saldo exactamente en cero si se permite."""
    cuenta = _crear_debito(client, saldo="500.00")
    res = client.post(
        "/api/movimientos",
        json={
            "fecha": "2027-01-06",
            "concepto": "Ultimo gasto",
            "tipo": "GASTO",
            "monto": "500.00",
            "cuenta_id": cuenta["id"],
        },
    )
    assert res.status_code == 201
    resumen = client.get("/api/resumen").json()
    saldos = {s["cuenta_id"]: Decimal(s["saldo"]) for s in resumen["saldo_por_cuenta"]}
    assert saldos[cuenta["id"]] == Decimal("0.00")


def test_gasto_credito_nunca_bloquea_y_suma_deuda(client):
    """S5: credito nunca bloquea y acumula deuda."""
    tarjeta = _crear_credito(client, nombre="Visa", limite="1000.00")
    res = client.post(
        "/api/movimientos",
        json={
            "fecha": "2027-01-10",
            "concepto": "Compra credito",
            "tipo": "GASTO",
            "monto": "5000.00",
            "cuenta_id": tarjeta["id"],
        },
    )
    assert res.status_code == 201
    resumen = client.get("/api/resumen").json()
    assert Decimal(resumen["deuda_total_tarjetas"]) == Decimal("5000.00")
    deudas = {d["cuenta_id"]: Decimal(d["deuda"]) for d in resumen["deuda_por_tarjeta"]}
    assert deudas[tarjeta["id"]] == Decimal("5000.00")


def test_pago_tarjeta_mueve_dinero_sin_contar_gasto(client):
    """S6: el pago de tarjeta baja el saldo y la deuda, sin ser gasto del dia."""
    debito = _crear_debito(client, saldo="10000.00")
    tarjeta = _crear_credito(client, nombre="Visa")
    client.post(
        "/api/movimientos",
        json={
            "fecha": "2027-01-10",
            "concepto": "Compra credito",
            "tipo": "GASTO",
            "monto": "3000.00",
            "cuenta_id": tarjeta["id"],
        },
    )
    res = client.post(
        "/api/movimientos",
        json={
            "fecha": "2027-01-20",
            "concepto": "Pago Visa",
            "tipo": "PAGO_TARJETA",
            "monto": "1000.00",
            "cuenta_id": debito["id"],
            "cuenta_destino_id": tarjeta["id"],
        },
    )
    assert res.status_code == 201
    resumen = client.get("/api/resumen").json()
    assert Decimal(resumen["deuda_total_tarjetas"]) == Decimal("2000.00")
    saldos = {s["cuenta_id"]: Decimal(s["saldo"]) for s in resumen["saldo_por_cuenta"]}
    assert saldos[debito["id"]] == Decimal("9000.00")


def test_pago_tarjeta_requiere_origen_y_destino(client):
    """S6: un pago de tarjeta sin destino es rechazado."""
    debito = _crear_debito(client)
    res = client.post(
        "/api/movimientos",
        json={
            "fecha": "2027-01-20",
            "concepto": "Pago sin destino",
            "tipo": "PAGO_TARJETA",
            "monto": "100.00",
            "cuenta_id": debito["id"],
        },
    )
    assert res.status_code == 422
    assert client.get("/api/movimientos").json() == []


def test_transferencia_mueve_entre_cuentas(client):
    """S7: la transferencia resta del origen y suma al destino."""
    origen = _crear_debito(client, nombre="Origen", saldo="1000.00")
    destino = _crear_debito(client, nombre="Destino", saldo="200.00")
    res = client.post(
        "/api/movimientos",
        json={
            "fecha": "2027-01-15",
            "concepto": "Ahorro",
            "tipo": "TRANSFERENCIA",
            "monto": "300.00",
            "cuenta_id": origen["id"],
            "cuenta_destino_id": destino["id"],
        },
    )
    assert res.status_code == 201
    resumen = client.get("/api/resumen").json()
    saldos = {s["cuenta_id"]: Decimal(s["saldo"]) for s in resumen["saldo_por_cuenta"]}
    assert saldos[origen["id"]] == Decimal("700.00")
    assert saldos[destino["id"]] == Decimal("500.00")


def test_subcategoria_de_otra_categoria_es_rechazada(client):
    """S2: la subcategoria debe pertenecer a la categoria elegida."""
    cat_a = client.post(
        "/api/categorias", json={"nombre": "Casa", "tipo": "EGRESO", "activo": True}
    ).json()
    cat_b = client.post(
        "/api/categorias", json={"nombre": "Ocio", "tipo": "EGRESO", "activo": True}
    ).json()
    sub_b = client.post(
        "/api/subcategorias",
        json={"categoria_id": cat_b["id"], "nombre": "Cine", "activo": True},
    ).json()
    cuenta = _crear_debito(client)
    res = client.post(
        "/api/movimientos",
        json={
            "fecha": "2027-01-05",
            "concepto": "Cine",
            "tipo": "GASTO",
            "monto": "100.00",
            "categoria_id": cat_a["id"],
            "subcategoria_id": sub_b["id"],
            "cuenta_id": cuenta["id"],
        },
    )
    assert res.status_code == 422
    assert "no pertenece" in res.json()["detail"]
    assert client.get("/api/movimientos").json() == []


def test_listado_filtra_por_fecha_tipo_y_cuenta(client):
    """S8: el listado ordena por fecha descendente y filtra."""
    cuenta = _crear_debito(client, saldo="10000.00")
    for fecha, tipo, monto in [
        ("2027-01-05", "GASTO", "100.00"),
        ("2027-02-10", "INGRESO", "500.00"),
        ("2027-03-15", "GASTO", "200.00"),
    ]:
        res = client.post(
            "/api/movimientos",
            json={
                "fecha": fecha,
                "concepto": f"Mov {fecha}",
                "tipo": tipo,
                "monto": monto,
                "cuenta_id": cuenta["id"],
            },
        )
        assert res.status_code == 201

    todos = client.get("/api/movimientos").json()
    assert [m["fecha"] for m in todos] == ["2027-03-15", "2027-02-10", "2027-01-05"]

    solo_gastos = client.get("/api/movimientos", params={"tipo": "GASTO"}).json()
    assert len(solo_gastos) == 2

    rango = client.get(
        "/api/movimientos", params={"desde": "2027-02-01", "hasta": "2027-03-31"}
    ).json()
    assert [m["fecha"] for m in rango] == ["2027-03-15", "2027-02-10"]

    por_cuenta = client.get(
        "/api/movimientos", params={"cuenta_id": cuenta["id"]}
    ).json()
    assert len(por_cuenta) == 3


def test_monto_debe_ser_positivo(client):
    """S1: el monto siempre es positivo; el signo lo da el tipo."""
    cuenta = _crear_debito(client)
    res = client.post(
        "/api/movimientos",
        json={
            "fecha": "2027-01-05",
            "concepto": "Negativo",
            "tipo": "GASTO",
            "monto": "-50.00",
            "cuenta_id": cuenta["id"],
        },
    )
    assert res.status_code == 422
    assert client.get("/api/movimientos").json() == []


def test_eliminar_movimiento_restaura_saldo(client):
    """S3: al eliminar un movimiento el saldo vuelve a su valor previo."""
    cuenta = _crear_debito(client, saldo="1000.00")
    mov = client.post(
        "/api/movimientos",
        json={
            "fecha": "2027-01-05",
            "concepto": "Mandado",
            "tipo": "GASTO",
            "monto": "250.00",
            "cuenta_id": cuenta["id"],
        },
    ).json()
    res = client.delete(f"/api/movimientos/{mov['id']}")
    assert res.status_code == 204
    resumen = client.get("/api/resumen").json()
    saldos = {s["cuenta_id"]: Decimal(s["saldo"]) for s in resumen["saldo_por_cuenta"]}
    assert saldos[cuenta["id"]] == Decimal("1000.00")


def test_saldo_resultante_por_movimiento(client):
    """S14: cada movimiento lleva el saldo que dejo en la cuenta que toco."""
    cuenta = _crear_debito(client, saldo="1000.00")
    # Orden cronologico: ingreso 500 -> 1500, gasto 200 -> 1300, gasto 100 -> 1200
    client.post(
        "/api/movimientos",
        json={
            "fecha": "2027-01-01",
            "concepto": "Ingreso",
            "tipo": "INGRESO",
            "monto": "500.00",
            "cuenta_id": cuenta["id"],
        },
    )
    client.post(
        "/api/movimientos",
        json={
            "fecha": "2027-01-02",
            "concepto": "Gasto A",
            "tipo": "GASTO",
            "monto": "200.00",
            "cuenta_id": cuenta["id"],
        },
    )
    client.post(
        "/api/movimientos",
        json={
            "fecha": "2027-01-03",
            "concepto": "Gasto B",
            "tipo": "GASTO",
            "monto": "100.00",
            "cuenta_id": cuenta["id"],
        },
    )

    listado = client.get("/api/movimientos").json()
    por_concepto = {m["concepto"]: Decimal(m["saldo_resultante"]) for m in listado}
    assert por_concepto["Ingreso"] == Decimal("1500.00")
    assert por_concepto["Gasto A"] == Decimal("1300.00")
    assert por_concepto["Gasto B"] == Decimal("1200.00")


def test_saldo_resultante_en_tarjeta_es_la_deuda(client):
    """S14: en una tarjeta de credito el saldo resultante es la deuda."""
    tarjeta = _crear_credito(client, nombre="Visa")
    client.post(
        "/api/movimientos",
        json={
            "fecha": "2027-01-01",
            "concepto": "Compra 1",
            "tipo": "GASTO",
            "monto": "1000.00",
            "cuenta_id": tarjeta["id"],
        },
    )
    client.post(
        "/api/movimientos",
        json={
            "fecha": "2027-01-02",
            "concepto": "Compra 2",
            "tipo": "GASTO",
            "monto": "500.00",
            "cuenta_id": tarjeta["id"],
        },
    )
    listado = client.get("/api/movimientos").json()
    por_concepto = {m["concepto"]: Decimal(m["saldo_resultante"]) for m in listado}
    assert por_concepto["Compra 1"] == Decimal("1000.00")
    assert por_concepto["Compra 2"] == Decimal("1500.00")
