from contextlib import asynccontextmanager
import os
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.database import Base, DEFAULT_DATABASE_URL, engine, get_db
from app.models import (
    Categoria,
    CuentaTarjeta,
    Subcategoria,
    TipoCategoria,
    TipoCuentaTarjeta,
)
from app.schemas import (
    CategoriaCreate,
    CategoriaRead,
    CategoriaUpdate,
    CuentaTarjetaCreate,
    CuentaTarjetaRead,
    CuentaTarjetaUpdate,
    SubcategoriaCreate,
    SubcategoriaRead,
    SubcategoriaUpdate,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if os.getenv("SKIP_DB_INIT") != "1":
        try:
            Base.metadata.create_all(bind=engine)
        except Exception:
            # Permite levantar la API aún si PostgreSQL no está arriba en el instante 0
            pass
    yield


app = FastAPI(
    title="Control de Gastos API",
    description="API local para control de ingresos, egresos, catálogos y tarjetas (PC y Celular)",
    version="0.1.0",
    lifespan=lifespan,
)

cors_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "*").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "default_database_driver": DEFAULT_DATABASE_URL.split("://")[0],
    }


# ==================== CATEGORÍAS (S3) ====================


@app.get("/api/categorias", response_model=List[CategoriaRead])
def listar_categorias(
    tipo: Optional[TipoCategoria] = Query(default=None),
    incluir_inactivas: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    query = db.query(Categoria)
    if tipo is not None:
        query = query.filter(Categoria.tipo == tipo)
    if not incluir_inactivas:
        query = query.filter(Categoria.activo.is_(True))
    return query.order_by(Categoria.tipo, Categoria.nombre).all()


@app.post(
    "/api/categorias",
    response_model=CategoriaRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_categoria(payload: CategoriaCreate, db: Session = Depends(get_db)):
    nueva = Categoria(
        nombre=payload.nombre,
        tipo=payload.tipo,
        activo=payload.activo,
    )
    db.add(nueva)
    db.commit()
    db.refresh(nueva)
    return nueva


@app.put("/api/categorias/{categoria_id}", response_model=CategoriaRead)
def actualizar_categoria(
    categoria_id: int,
    payload: CategoriaUpdate,
    db: Session = Depends(get_db),
):
    categoria = db.query(Categoria).filter(Categoria.id == categoria_id).first()
    if not categoria:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Categoría no encontrada.",
        )
    categoria.nombre = payload.nombre
    categoria.tipo = payload.tipo
    categoria.activo = payload.activo
    db.commit()
    db.refresh(categoria)
    return categoria


@app.delete(
    "/api/categorias/{categoria_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def eliminar_categoria(categoria_id: int, db: Session = Depends(get_db)):
    categoria = db.query(Categoria).filter(Categoria.id == categoria_id).first()
    if not categoria:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Categoría no encontrada.",
        )
    db.delete(categoria)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ==================== SUBCATEGORÍAS (S3) ====================


@app.get("/api/subcategorias", response_model=List[SubcategoriaRead])
def listar_subcategorias(
    categoria_id: Optional[int] = Query(default=None),
    incluir_inactivas: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    query = db.query(Subcategoria)
    if categoria_id is not None:
        query = query.filter(Subcategoria.categoria_id == categoria_id)
    if not incluir_inactivas:
        query = query.filter(Subcategoria.activo.is_(True))
    return query.order_by(Subcategoria.nombre).all()


@app.post(
    "/api/subcategorias",
    response_model=SubcategoriaRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_subcategoria(payload: SubcategoriaCreate, db: Session = Depends(get_db)):
    categoria = (
        db.query(Categoria).filter(Categoria.id == payload.categoria_id).first()
    )
    if not categoria:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La categoría padre indicada no existe.",
        )
    nueva = Subcategoria(
        categoria_id=payload.categoria_id,
        nombre=payload.nombre,
        activo=payload.activo,
    )
    db.add(nueva)
    db.commit()
    db.refresh(nueva)
    return nueva


@app.put("/api/subcategorias/{subcategoria_id}", response_model=SubcategoriaRead)
def actualizar_subcategoria(
    subcategoria_id: int,
    payload: SubcategoriaUpdate,
    db: Session = Depends(get_db),
):
    subcategoria = (
        db.query(Subcategoria).filter(Subcategoria.id == subcategoria_id).first()
    )
    if not subcategoria:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subcategoría no encontrada.",
        )
    categoria = (
        db.query(Categoria).filter(Categoria.id == payload.categoria_id).first()
    )
    if not categoria:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La categoría padre indicada no existe.",
        )
    subcategoria.categoria_id = payload.categoria_id
    subcategoria.nombre = payload.nombre
    subcategoria.activo = payload.activo
    db.commit()
    db.refresh(subcategoria)
    return subcategoria


@app.delete(
    "/api/subcategorias/{subcategoria_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def eliminar_subcategoria(subcategoria_id: int, db: Session = Depends(get_db)):
    subcategoria = (
        db.query(Subcategoria).filter(Subcategoria.id == subcategoria_id).first()
    )
    if not subcategoria:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subcategoría no encontrada.",
        )
    db.delete(subcategoria)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ==================== CUENTAS Y TARJETAS (S4) ====================


@app.get("/api/cuentas-tarjetas", response_model=List[CuentaTarjetaRead])
def listar_cuentas_tarjetas(
    tipo: Optional[TipoCuentaTarjeta] = Query(default=None),
    incluir_inactivas: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    query = db.query(CuentaTarjeta)
    if tipo is not None:
        query = query.filter(CuentaTarjeta.tipo == tipo)
    if not incluir_inactivas:
        query = query.filter(CuentaTarjeta.activo.is_(True))
    return query.order_by(CuentaTarjeta.tipo, CuentaTarjeta.nombre).all()


@app.post(
    "/api/cuentas-tarjetas",
    response_model=CuentaTarjetaRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_cuenta_tarjeta(payload: CuentaTarjetaCreate, db: Session = Depends(get_db)):
    nueva = CuentaTarjeta(
        nombre=payload.nombre,
        tipo=payload.tipo,
        saldo_inicial=payload.saldo_inicial,
        limite_credito=payload.limite_credito,
        dia_corte=payload.dia_corte,
        dia_pago=payload.dia_pago,
        activo=payload.activo,
    )
    db.add(nueva)
    db.commit()
    db.refresh(nueva)
    return nueva


@app.put("/api/cuentas-tarjetas/{cuenta_id}", response_model=CuentaTarjetaRead)
def actualizar_cuenta_tarjeta(
    cuenta_id: int,
    payload: CuentaTarjetaUpdate,
    db: Session = Depends(get_db),
):
    cuenta = db.query(CuentaTarjeta).filter(CuentaTarjeta.id == cuenta_id).first()
    if not cuenta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cuenta o tarjeta no encontrada.",
        )
    cuenta.nombre = payload.nombre
    cuenta.tipo = payload.tipo
    cuenta.saldo_inicial = payload.saldo_inicial
    cuenta.limite_credito = payload.limite_credito
    cuenta.dia_corte = payload.dia_corte
    cuenta.dia_pago = payload.dia_pago
    cuenta.activo = payload.activo
    db.commit()
    db.refresh(cuenta)
    return cuenta


@app.delete(
    "/api/cuentas-tarjetas/{cuenta_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def eliminar_cuenta_tarjeta(cuenta_id: int, db: Session = Depends(get_db)):
    cuenta = db.query(CuentaTarjeta).filter(CuentaTarjeta.id == cuenta_id).first()
    if not cuenta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cuenta o tarjeta no encontrada.",
        )
    db.delete(cuenta)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
