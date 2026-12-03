"""Dependencias compartidas de FastAPI: servicio de ML, almacenamiento y usuario actual."""

from __future__ import annotations

import re

from fastapi import Header, HTTPException, Request

from src.backend.services.chat_service import ChatService
from src.backend.storage import TravelStorage

USER_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def get_service(request: Request) -> ChatService:
    """Servicio con los modelos cargados o 503 si no están disponibles."""
    service = request.app.state.service
    if service is None:
        raise HTTPException(status_code=503, detail=request.app.state.load_error or "Modelos no disponibles.")
    return service


def get_storage(request: Request) -> TravelStorage:
    """Base de datos SQLite del viajero."""
    return request.app.state.storage


def get_user_id(request: Request, x_user_id: str | None = Header(None)) -> str:
    """Usuario de la cabecera ``X-User-Id`` (o el usuario por defecto de la configuración)."""
    user_id = x_user_id or request.app.state.settings.default_user
    if not USER_ID.match(user_id):
        raise HTTPException(status_code=400, detail="El identificador de usuario no es válido.")
    return user_id
