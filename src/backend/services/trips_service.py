"""Lógica de reservas y perfil: presupuesto del hospedaje, checklist, notificaciones y resumen del viajero."""

from __future__ import annotations

import math
from datetime import date
from typing import Any

from src.backend.storage import TravelStorage, new_id

BASE_CHECKLIST = ["Documento de identidad", "Confirmar transporte al destino", "Efectivo y tarjetas",
                  "Cargador y batería externa", "Seguro o carné de salud"]
CLIMATE_ITEMS = {"cálido": "Protector solar y vestido de baño", "tropical húmedo": "Repelente e impermeable",
                 "frío": "Ropa abrigada y chaqueta", "templado": "Una chaqueta liviana", "desértico": "Gorra, agua y bloqueador"}


def default_checklist(clima: str | None) -> list[dict[str, Any]]:
    """Checklist básico del viaje con un ítem según el clima del destino."""
    items = BASE_CHECKLIST + ([CLIMATE_ITEMS[clima]] if clima in CLIMATE_ITEMS else [])
    return [{"id": new_id(), "text": text, "done": False} for text in items]


def reservation_budget(reservation: dict[str, Any]) -> dict[str, int]:
    """Noches x habitaciones (2 personas por habitación) x precio por noche."""
    hotel, schedule = reservation["hotel"], reservation.get("schedule")
    nights = hotel.get("nights") or 1
    rooms = 1
    if schedule:
        nights = (date.fromisoformat(str(schedule["check_out"])) - date.fromisoformat(str(schedule["check_in"]))).days
        rooms = max(1, math.ceil(int(schedule.get("huespedes") or 1) / 2))
    return {"noches": nights, "habitaciones": rooms, "total_cop": int(hotel.get("price_per_night_cop") or 0) * nights * rooms}


def with_budget(reservation: dict[str, Any]) -> dict[str, Any]:
    """Agrega el bloque ``presupuesto`` que muestra el frontend."""
    return {**reservation, "presupuesto": reservation_budget(reservation)}


def notifications(reservations: list[dict[str, Any]], today: date | None = None) -> dict[str, Any]:
    """Avisos de la campanita: reservas por agendar, viajes próximos (≤14 días) y agendados."""
    today = today or date.today()
    items = []
    for r in reservations:
        name = r["hotel"]["title"]
        if r["status"] == "reservado":
            items.append({"id": f"agendar-{r['id']}", "tipo": "agendar", "reservation_id": r["id"],
                          "titulo": "Agenda tus fechas", "mensaje": f"Elige días y horarios para {name}."})
            continue
        days = (date.fromisoformat(str(r["schedule"]["check_in"])) - today).days
        if 0 <= days <= 14:
            when = "hoy" if days == 0 else "mañana" if days == 1 else f"en {days} días"
            items.append({"id": f"proximo-{r['id']}", "tipo": "proximo", "reservation_id": r["id"],
                          "titulo": "Tu viaje se acerca", "mensaje": f"Llegas a {name} {when}. Revisa tu checklist."})
        else:
            items.append({"id": f"confirmado-{r['id']}", "tipo": "confirmado", "reservation_id": r["id"],
                          "titulo": "Viaje agendado", "mensaje": f"{name}: entrada {r['schedule']['check_in']}."})
    pending = sum(1 for i in items if i["tipo"] != "confirmado")
    return {"pendientes": pending, "reservas_activas": len(reservations), "items": items}


def build_profile(storage: TravelStorage, user_id: str, today: date | None = None) -> dict[str, Any]:
    """Vista de usuario: perfil + viajes + favoritos + resumen (próximo viaje y presupuesto total)."""
    today = today or date.today()
    profile = storage.get_profile(user_id)
    trips = [with_budget(r) for r in storage.list_reservations(user_id)]
    favorites = storage.list_favorites(user_id)
    scheduled = [t for t in trips if t["status"] == "agendado"]
    upcoming = sorted((t for t in scheduled if date.fromisoformat(str(t["schedule"]["check_in"])) >= today),
                      key=lambda t: str(t["schedule"]["check_in"]))
    return {
        "nombre": profile["nombre"], "preferencias": profile["preferencias"], "viajes": trips, "favoritos": favorites,
        "resumen": {"reservas": len(trips), "agendados": len(scheduled), "favoritos": len(favorites),
                    "chats": len(storage.list_chats(user_id)),
                    "presupuesto_total_cop": sum(t["presupuesto"]["total_cop"] for t in trips),
                    "proximo_viaje": upcoming[0] if upcoming else None},
    }
