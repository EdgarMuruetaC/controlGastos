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


def test_health_and_database_url_config(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert "postgresql" in data["default_database_driver"]


def test_categorias_y_subcategorias_crud(client):
    # 1. Crear categoría de EGRESO y categoría de INGRESO (S3)
    res_cat = client.post(
        "/api/categorias",
        json={"nombre": "Vivienda", "tipo": "EGRESO", "activo": True},
    )
    assert res_cat.status_code == 201
    cat_vivienda = res_cat.json()
    assert cat_vivienda["nombre"] == "Vivienda"
    assert cat_vivienda["tipo"] == "EGRESO"
    assert cat_vivienda["activo"] is True
    assert cat_vivienda["subcategorias"] == []

    res_ing = client.post(
        "/api/categorias",
        json={"nombre": "Sueldo", "tipo": "INGRESO", "activo": True},
    )
    assert res_ing.status_code == 201

    # 2. Rechazar tipo inválido y verificar que no se guardó
    res_bad = client.post(
        "/api/categorias",
        json={"nombre": "Invalida", "tipo": "OTRO"},
    )
    assert res_bad.status_code == 422
    assert len(client.get("/api/categorias").json()) == 2

    # 3. Crear subcategorías asociadas a Vivienda (S3)
    res_sub1 = client.post(
        "/api/subcategorias",
        json={"categoria_id": cat_vivienda["id"], "nombre": "Luz", "activo": True},
    )
    assert res_sub1.status_code == 201
    sub_luz = res_sub1.json()
    assert sub_luz["nombre"] == "Luz"
    assert sub_luz["categoria_id"] == cat_vivienda["id"]
    assert sub_luz["activo"] is True

    # Subcategoría con categoría inexistente debe dar 404 y no alterar conteo
    res_sub_404 = client.post(
        "/api/subcategorias",
        json={"categoria_id": 9999, "nombre": "Fantasma", "activo": True},
    )
    assert res_sub_404.status_code == 404
    assert len(client.get("/api/subcategorias").json()) == 1

    # 4.Editar y desactivar subcategoría y categoría
    res_sub_upd = client.put(
        f"/api/subcategorias/{sub_luz['id']}",
        json={"categoria_id": cat_vivienda["id"], "nombre": "Luz y Fuerza", "activo": False},
    )
    assert res_sub_upd.status_code == 200
    assert res_sub_upd.json()["nombre"] == "Luz y Fuerza"
    assert res_sub_upd.json()["activo"] is False

    res_cat_upd = client.put(
        f"/api/categorias/{cat_vivienda['id']}",
        json={"nombre": "Hogar y Vivienda", "tipo": "EGRESO", "activo": False},
    )
    assert res_cat_upd.status_code == 200
    updated_cat = res_cat_upd.json()
    assert updated_cat["nombre"] == "Hogar y Vivienda"
    assert updated_cat["activo"] is False
    assert len(updated_cat["subcategorias"]) == 1
    assert updated_cat["subcategorias"][0]["nombre"] == "Luz y Fuerza"


def test_cuentas_tarjetas_debito_y_credito_validaciones(client):
    # 1. Crear cuenta de DEBITO_EFECTIVO (S4)
    res_deb = client.post(
        "/api/cuentas-tarjetas",
        json={
            "nombre": "BBVA Débito",
            "tipo": "DEBITO_EFECTIVO",
            "saldo_inicial": 15500.50,
            "activo": True,
        },
    )
    assert res_deb.status_code == 201
    debito = res_deb.json()
    assert debito["nombre"] == "BBVA Débito"
    assert debito["tipo"] == "DEBITO_EFECTIVO"
    assert Decimal(str(debito["saldo_inicial"])) == Decimal("15500.50")
    assert debito["dia_corte"] is None
    assert debito["dia_pago"] is None

    # 2. Crear tarjeta de CREDITO válida con dia_corte y dia_pago (S4)
    res_cred = client.post(
        "/api/cuentas-tarjetas",
        json={
            "nombre": "Visa Oro",
            "tipo": "CREDITO",
            "saldo_inicial": 0,
            "limite_credito": 50000.00,
            "dia_corte": 15,
            "dia_pago": 5,
            "activo": True,
        },
    )
    assert res_cred.status_code == 201
    credito = res_cred.json()
    assert credito["tipo"] == "CREDITO"
    assert Decimal(str(credito["limite_credito"])) == Decimal("50000.00")
    assert credito["dia_corte"] == 15
    assert credito["dia_pago"] == 5

    # 3. Rechazar tarjeta de CREDITO sin dia_corte o dia_pago o con día fuera de 1..31 (S4)
    res_missing_corte = client.post(
        "/api/cuentas-tarjetas",
        json={
            "nombre": "Mastercard Incompleta",
            "tipo": "CREDITO",
            "limite_credito": 20000,
            "dia_pago": 10,
        },
    )
    assert res_missing_corte.status_code == 422

    res_invalid_day = client.post(
        "/api/cuentas-tarjetas",
        json={
            "nombre": "Mastercard Dia 35",
            "tipo": "CREDITO",
            "limite_credito": 20000,
            "dia_corte": 35,
            "dia_pago": 10,
        },
    )
    assert res_invalid_day.status_code == 422

    # Verificar que las entradas rechazadas no modificaron los datos almacenados
    listado = client.get("/api/cuentas-tarjetas").json()
    assert len(listado) == 2

    # 4. Actualizar y desactivar tarjeta
    res_upd = client.put(
        f"/api/cuentas-tarjetas/{credito['id']}",
        json={
            "nombre": "Visa Platinum",
            "tipo": "CREDITO",
            "saldo_inicial": 0,
            "limite_credito": 75000.00,
            "dia_corte": 20,
            "dia_pago": 8,
            "activo": False,
        },
    )
    assert res_upd.status_code == 200
    assert res_upd.json()["nombre"] == "Visa Platinum"
    assert res_upd.json()["dia_corte"] == 20
    assert res_upd.json()["activo"] is False
