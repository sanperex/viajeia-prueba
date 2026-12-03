"""Carga datos de ejemplo del usuario ``demo``: perfil, reservas (una agendada), favoritos y un chat.

Uso (desde la raíz):  python -m src.backend.seed          # agrega si el usuario está vacío
                      python -m src.backend.seed --reset  # borra los datos del usuario y vuelve a cargar
"""

from __future__ import annotations

import argparse
import os
from datetime import date, timedelta

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "4")

from src.backend.config import get_settings
from src.backend.services.chat_service import ChatService
from src.backend.services.trips_service import default_checklist
from src.backend.storage import TravelStorage
from src.ml_core.hotel_ranker import HotelRanker
from src.ml_core.nlp_engine import NLPEngine
from src.ml_core.recommender import HybridRecommender

USER = "demo"


def _snapshot(card: dict) -> dict:
    keys = ("id", "type", "title", "subtitle", "image_url", "rating", "tags", "nights", "price_per_night_cop",
            "estimated_cost_cop", "metrics")
    return {k: card.get(k) for k in keys}


def seed(storage: TravelStorage, service: ChatService, reset: bool = False) -> str:
    """Puebla el usuario demo con datos realistas generados por los mismos modelos del backend."""
    if reset:
        for r in storage.list_reservations(USER):
            storage.delete_reservation(USER, r["id"])
        for f in storage.list_favorites(USER):
            storage.delete_favorite(USER, f["key"])
        storage.clear_chats(USER)
    if storage.list_reservations(USER) or storage.list_chats(USER):
        return "El usuario demo ya tiene datos. Usa --reset para recargarlos."

    storage.update_profile(USER, "Viajero Demo", {"presupuesto_cop": 2_000_000, "clima": "cálido",
                                                  "estilos": ["playa", "gastronomía"], "acompanantes": "pareja"})
    # Chat de ejemplo hecho con el motor real.
    context: dict = {}
    for text in ("Hoteles en Cartagena", "Quiero ir 4 días a Santa Marta, ¿cuánto presupuesto necesito?"):
        result = service.handle(text, context)
        context = result["context"]
        assistant = {"role": "assistant", "text": result["reply"], "cards": result["cards"],
                     "suggestions": result["suggestions"],
                     "meta": {"intent": result["intent"], "intentLabel": result["intent_label"],
                              "confidence": result["confidence"], "mode": result["mode"]}}
        storage.append_turn(USER, "demo-chat-1", text, assistant, context)

    hotels = service.browse_hotels(destino="Cartagena", noches=3, limit=2)
    first = storage.create_reservation(USER, _snapshot(hotels[0]), default_checklist("cálido"), chat_id="demo-chat-1")
    check_in = date.today() + timedelta(days=10)
    storage.schedule_reservation(USER, first["id"], {"check_in": check_in.isoformat(),
                                                     "check_out": (check_in + timedelta(days=3)).isoformat(),
                                                     "hora_llegada": "15:00", "hora_salida": "12:00", "huespedes": 2})
    santa_marta = service.browse_hotels(destino="Santa Marta", noches=2, limit=1)
    if santa_marta:
        storage.create_reservation(USER, _snapshot(santa_marta[0]), default_checklist("cálido"), chat_id="demo-chat-1")
    for name in ("Salento", "Villa de Leyva"):
        resolved = service.resolve_destino(name)
        if not resolved:
            continue
        est = service.estimate_trip(resolved, 3)
        if est["cards"]:
            card = est["cards"][0]
            storage.add_favorite(USER, f"destino-{card['id']}", {k: card.get(k) for k in
                                 ("id", "type", "title", "subtitle", "image_url", "rating", "tags", "clima", "days",
                                  "price_per_day_cop", "estimated_cost_cop")})
    return "Listo: perfil, 1 chat, 2 reservas (1 agendada) y 2 favoritos para el usuario demo."


def main() -> None:
    """Punto de entrada de consola."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reset", action="store_true", help="Borra y recarga los datos del usuario demo")
    args = parser.parse_args()
    settings = get_settings()
    service = ChatService(NLPEngine.load(), HybridRecommender.load(), HotelRanker.load())
    storage = TravelStorage(settings.db_path)
    print(seed(storage, service, reset=args.reset))
    print(f"Base de datos: {settings.db_path}")
    storage.close()


if __name__ == "__main__":
    main()
