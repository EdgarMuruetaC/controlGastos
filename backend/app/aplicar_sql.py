#!/usr/bin/env python
"""Aplica los scripts SQL de backend/sql/ contra la base configurada.

Uso:
    python -m app.aplicar_sql            # usa DATABASE_URL del ambiente activo
    APP_ENV=produccion python -m app.aplicar_sql

Los scripts son idempotentes (IF NOT EXISTS): se pueden correr varias veces
sin error y sin tocar tablas ajenas al proyecto.
"""
import sys
from pathlib import Path

from sqlalchemy import text

from app.config import load_env

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"


def scripts_ordenados() -> list[Path]:
    """Devuelve los .sql del directorio ordenados por nombre (001_, 002_, ...)."""
    return sorted(SQL_DIR.glob("*.sql"))


def aplicar() -> int:
    env = load_env()
    # Import tardío: database.py lee DATABASE_URL al importarse.
    from app.database import DATABASE_URL, engine

    scripts = scripts_ordenados()
    if not scripts:
        print(f"No hay scripts SQL en {SQL_DIR}")
        return 1

    print(f"Ambiente: {env}")
    print(f"Base:     {DATABASE_URL}")
    print(f"Scripts:  {len(scripts)}")

    with engine.begin() as conn:
        for script in scripts:
            print(f"  -> {script.name}")
            conn.execute(text(script.read_text(encoding="utf-8")))

    print("Listo. Esquema aplicado.")
    return 0


if __name__ == "__main__":
    sys.exit(aplicar())
