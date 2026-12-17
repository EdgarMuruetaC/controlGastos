import os
from pathlib import Path

from dotenv import load_dotenv

# Raíz del backend (donde viven los archivos .env.<ambiente>)
BACKEND_DIR = Path(__file__).resolve().parent.parent

# Ambiente por defecto cuando APP_ENV no está definido.
DEFAULT_ENV = "local"


def current_env() -> str:
    """Devuelve el ambiente activo según APP_ENV (por defecto 'local')."""
    return os.getenv("APP_ENV", DEFAULT_ENV).strip() or DEFAULT_ENV


def env_file_for(env: str) -> Path:
    """Ruta del archivo de configuración del ambiente indicado."""
    return BACKEND_DIR / f".env.{env}"


def load_env(env: str | None = None) -> str:
    """Carga el archivo .env.<ambiente> sin sobreescribir variables ya presentes.

    Las variables reales del sistema (o del contenedor) siempre ganan sobre el
    archivo, de modo que apuntar a otro ambiente requiere solo cambiar APP_ENV
    o exportar DATABASE_URL, nunca tocar código fuente.
    """
    active = env or current_env()
    path = env_file_for(active)
    if path.is_file():
        load_dotenv(path, override=False)
    return active
