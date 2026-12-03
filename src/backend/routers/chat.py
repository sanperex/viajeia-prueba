"""Endpoint conversacional: NLP -> recomendador / ranker -> respuesta + tarjetas."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from src.backend.deps import get_service, get_storage, get_user_id
from src.backend.schemas.travel import ChatRequest, ChatResponse
from src.backend.services.chat_service import ChatService
from src.backend.storage import TravelStorage

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, service: ChatService = Depends(get_service),
         storage: TravelStorage = Depends(get_storage), user_id: str = Depends(get_user_id)) -> ChatResponse:
    """Procesa un turno del chat.

    Recibe el mensaje (texto o voz transcrita) y el contexto acumulado; clasifica la
    intención, extrae entidades y responde con tarjetas (todas dentro del presupuesto, RN-01).
    Si llega ``chat_id`` el turno queda guardado en el historial del usuario.
    """
    result = service.handle(payload.message, payload.context.model_dump())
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
