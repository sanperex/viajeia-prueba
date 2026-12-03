"""Historial de chats, favoritos y perfil del viajero (vista "Mis viajes")."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Path, Response

from src.backend.deps import get_storage, get_user_id
from src.backend.schemas.user import (ChatDetail, ChatSummary, ChatUpsert, Favorite, FavoriteIn, Profile,
                                      ProfileUpdate, SyncState)
from src.backend.services.trips_service import build_profile
from src.backend.storage import TravelStorage

router = APIRouter(prefix="/api", tags=["usuario"])
CHAT_ID = Path(..., pattern=r"^[A-Za-z0-9_-]{1,64}$")


# ------------------------------ Chats ------------------------------
@router.get("/chats", response_model=list[ChatSummary])
def list_chats(storage: TravelStorage = Depends(get_storage), user_id: str = Depends(get_user_id)) -> list[ChatSummary]:
    """Chats del usuario (resumen para el sidebar)."""
    return storage.list_chats(user_id)


@router.get("/chats/{chat_id}", response_model=ChatDetail)
def get_chat(chat_id: str = CHAT_ID, storage: TravelStorage = Depends(get_storage),
             user_id: str = Depends(get_user_id)) -> ChatDetail:
    """Chat completo con sus mensajes y contexto."""
    chat = storage.get_chat(user_id, chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="No encontré ese chat.")
    return chat


@router.put("/chats/{chat_id}", response_model=ChatDetail)
def upsert_chat(payload: ChatUpsert, chat_id: str = CHAT_ID, storage: TravelStorage = Depends(get_storage),
                user_id: str = Depends(get_user_id)) -> ChatDetail:
    """Crea o reemplaza un chat (sincroniza lo que se escribió sin conexión)."""
    return storage.upsert_chat(user_id, chat_id, payload.title, payload.messages, payload.context, payload.updated_at)


@router.delete("/chats/{chat_id}", status_code=204)
def delete_chat(chat_id: str = CHAT_ID, storage: TravelStorage = Depends(get_storage),
                user_id: str = Depends(get_user_id)) -> Response:
    """Borra solo ese chat; los demás quedan intactos."""
    if not storage.delete_chat(user_id, chat_id):
        raise HTTPException(status_code=404, detail="No encontré ese chat.")
    return Response(status_code=204)


@router.delete("/chats", status_code=204)
def clear_chats(storage: TravelStorage = Depends(get_storage), user_id: str = Depends(get_user_id)) -> Response:
    """Limpia todo el historial de chats (no borra reservas ni favoritos)."""
    storage.clear_chats(user_id)
    return Response(status_code=204)


# ------------------------------ Favoritos ------------------------------
@router.get("/favoritos", response_model=list[Favorite])
def list_favorites(storage: TravelStorage = Depends(get_storage), user_id: str = Depends(get_user_id)) -> list[Favorite]:
    """Destinos y hoteles guardados."""
    return storage.list_favorites(user_id)


@router.post("/favoritos", response_model=Favorite, status_code=201)
def add_favorite(payload: FavoriteIn, storage: TravelStorage = Depends(get_storage),
                 user_id: str = Depends(get_user_id)) -> Favorite:
    """Guarda un destino u hotel. La clave es ``<tipo>-<id>``."""
    card = payload.card.model_dump(exclude_none=True)
    return storage.add_favorite(user_id, f"{payload.card.type}-{payload.card.id}", card)


@router.delete("/favoritos/{key}", status_code=204)
def delete_favorite(key: str = Path(..., pattern=r"^(destino|hotel)-\d+$"), storage: TravelStorage = Depends(get_storage),
                    user_id: str = Depends(get_user_id)) -> Response:
    """Quita un favorito."""
    if not storage.delete_favorite(user_id, key):
        raise HTTPException(status_code=404, detail="Ese favorito no existe.")
    return Response(status_code=204)


# ------------------------------ Perfil ------------------------------
@router.get("/perfil", response_model=Profile)
def get_profile(storage: TravelStorage = Depends(get_storage), user_id: str = Depends(get_user_id)) -> Profile:
    """Vista de usuario: nombre, preferencias, viajes reservados/agendados, favoritos y resumen."""
    return build_profile(storage, user_id)


@router.put("/perfil", response_model=Profile)
def update_profile(payload: ProfileUpdate, storage: TravelStorage = Depends(get_storage),
                   user_id: str = Depends(get_user_id)) -> Profile:
    """Cambia nombre y/o preferencias de viaje (la IA las usa como contexto inicial)."""
    prefs = payload.preferencias.model_dump() if payload.preferencias else None
    storage.update_profile(user_id, payload.nombre, prefs)
    return build_profile(storage, user_id)


@router.get("/sync", response_model=SyncState)
def sync_state(storage: TravelStorage = Depends(get_storage), user_id: str = Depends(get_user_id)) -> SyncState:
    """Todo el estado del usuario en una llamada (carga inicial del frontend)."""
    return {"perfil": build_profile(storage, user_id), "chats": storage.list_chats(user_id, full=True)}
