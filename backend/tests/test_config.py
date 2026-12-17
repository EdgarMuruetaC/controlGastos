import os

from app import config


def test_current_env_defaults_to_local(monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    assert config.current_env() == "local"


def test_current_env_reads_app_env(monkeypatch):
    monkeypatch.setenv("APP_ENV", "produccion")
    assert config.current_env() == "produccion"


def test_env_file_for_points_to_backend_dir():
    path = config.env_file_for("produccion")
    assert path.name == ".env.produccion"
    assert path.parent == config.BACKEND_DIR


def test_load_env_reads_selected_file_without_overriding_system(monkeypatch, tmp_path):
    env_file = tmp_path / ".env.prueba"
    env_file.write_text("DATABASE_URL=desde-archivo\nCORS_ORIGINS=desde-archivo\n")
    monkeypatch.setattr(config, "BACKEND_DIR", tmp_path)
    monkeypatch.setenv("DATABASE_URL", "desde-sistema")
    monkeypatch.delenv("CORS_ORIGINS", raising=False)

    active = config.load_env("prueba")

    assert active == "prueba"
    # La variable del sistema gana sobre el archivo.
    assert os.environ["DATABASE_URL"] == "desde-sistema"
    # La variable ausente en el sistema se toma del archivo.
    assert os.environ["CORS_ORIGINS"] == "desde-archivo"


def test_load_env_missing_file_is_not_an_error(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "BACKEND_DIR", tmp_path)
    assert config.load_env("no-existe") == "no-existe"
