"""Configuración del backend leída de variables de entorno (y de un archivo ``.env`` opcional).

Variables (ver ``.env.example``):
    VIAJAIA_DB_PATH          Ruta del archivo SQLite con chats, reservas y perfil.
    VIAJAIA_ALLOWED_ORIGINS  Orígenes CORS separados por coma.
    VIAJAIA_DEFAULT_USER     Usuario que se usa si la petición no envía ``X-User-Id``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]


def load_dotenv(path: Path = ROOT_DIR / ".env") -> None:
    """Carga ``CLAVE=valor`` de un ``.env`` sin pisar variables ya definidas (sin dependencias extra)."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@dataclass(frozen=True)
class Settings:
    """Valores de configuración ya resueltos."""

    db_path: Path
    allowed_origins: list[str]
    default_user: str


def get_settings() -> Settings:
    """Lee la configuración en el momento de la llamada (las pruebas pueden cambiar el entorno)."""
    load_dotenv()
    db = Path(os.environ.get("VIAJAIA_DB_PATH", "data/app/viajaia.db"))
    origins = os.environ.get("VIAJAIA_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    return Settings(
        db_path=db if db.is_absolute() else ROOT_DIR / db,
        allowed_origins=[o.strip() for o in origins.split(",") if o.strip()],
        default_user=os.environ.get("VIAJAIA_DEFAULT_USER", "demo"),
    )
