"""Endpoint conversacional: NLP -> recomendador / ranker -> respuesta + tarjetas."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from src.backend.deps import get_service, get_storage, get_user_id
from src.backend.schemas.travel import ChatRequest, ChatResponse
from src.backend.services.chat_service import ChatService
from src.backend.storage import TravelStorage

router = APIRouter(prefix="/api", tags=["chat"])


def with_profile_defaults(context: dict, prefs: dict) -> dict:
    """Completa el contexto con las preferencias guardadas en "Mis viajes".

    Solo llena lo que la conversación todavía no definió: lo que el usuario dice en
    el chat siempre tiene prioridad sobre el perfil.
    """
    ctx = dict(context)
    if not ctx.get("presupuesto_cop") and prefs.get("presupuesto_cop"):
        ctx["presupuesto_cop"] = prefs["presupuesto_cop"]
    if not ctx.get("estilos") and prefs.get("estilos"):
        ctx["estilos"] = list(prefs["estilos"])
    if not ctx.get("clima_preferido") and prefs.get("clima"):
        ctx["clima_preferido"] = prefs["clima"]
    if not ctx.get("acompanantes") and prefs.get("acompanantes"):
        ctx["acompanantes"] = prefs["acompanantes"]
    return ctx


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, service: ChatService = Depends(get_service),
         storage: TravelStorage = Depends(get_storage), user_id: str = Depends(get_user_id)) -> ChatResponse:
    """Procesa un turno del chat.

    Recibe el mensaje (texto o voz transcrita) y el contexto acumulado; clasifica la
    intención, extrae entidades y responde con tarjetas (todas dentro del presupuesto, RN-01).
    Si llega ``chat_id`` el turno queda guardado en el historial del usuario.
    """
    context = with_profile_defaults(payload.context.model_dump(), storage.get_profile(user_id)["preferencias"])
    result = service.handle(payload.message, context)
    response = ChatResponse(**result, chat_id=payload.chat_id)
    if payload.chat_id:
        assistant = {
            "role": "assistant", "text": response.reply,
            "cards": [card.model_dump() for card in response.cards], "suggestions": response.suggestions,
            "meta": {"intent": response.intent, "intentLabel": response.intent_label,
                     "confidence": response.confidence, "mode": response.mode},
        }
        storage.append_turn(user_id, payload.chat_id, payload.message, assistant, response.context.model_dump())
    return response
