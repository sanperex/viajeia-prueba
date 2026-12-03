"""Reservas de hotel, agenda de fechas/horarios, checklist y notificaciones (campanita)."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from src.backend.deps import get_service, get_storage, get_user_id
from src.backend.schemas.user import (ChecklistUpdate, NotificationList, Reservation, ReservationCreate,
                                      ScheduleRequest)
from src.backend.services.chat_service import ChatService
from src.backend.services.trips_service import default_checklist, notifications, with_budget
from src.backend.storage import TravelStorage

router = APIRouter(prefix="/api", tags=["reservas"])


def _get_or_404(storage: TravelStorage, user_id: str, reservation_id: str) -> dict:
    reservation = storage.get_reservation(user_id, reservation_id)
    if not reservation:
        raise HTTPException(status_code=404, detail="No encontré esa reserva.")
    return reservation


@router.post("/reservas", response_model=Reservation, status_code=201)
def create_reservation(payload: ReservationCreate, response: Response, service: ChatService = Depends(get_service),
                       storage: TravelStorage = Depends(get_storage),
                       user_id: str = Depends(get_user_id)) -> Reservation:
    """Reserva un hotel del catálogo (estado ``reservado``).

    Es idempotente por ``id``: repetir la misma petición devuelve la reserva existente (protege del doble clic).
    Otra reserva distinta sobre el mismo hotel responde 409.
    """
    if payload.id and (existing := storage.get_reservation(user_id, payload.id)):
        response.status_code = 200
        return with_budget(existing)
    if storage.find_reservation_by_hotel(user_id, payload.hotel_id):
        raise HTTPException(status_code=409, detail="Ya tienes una reserva en este hotel.")
    hotel = service.hotel_card(payload.hotel_id, payload.noches)
    if not hotel:
        raise HTTPException(status_code=404, detail="No encontré ese hotel.")
    destino = service.destino_info(hotel["subtitle"].split(" · ")[0]) or {}
    snapshot = {k: hotel.get(k) for k in ("id", "type", "title", "subtitle", "image_url", "rating", "tags", "nights",
                                          "price_per_night_cop", "estimated_cost_cop", "metrics")}
    created = storage.create_reservation(user_id, snapshot, default_checklist(destino.get("clima")),
                                         payload.chat_id, payload.id, payload.created_at)
    return with_budget(created)


@router.get("/reservas", response_model=list[Reservation])
def list_reservations(estado: Literal["reservado", "agendado"] | None = Query(None),
                      storage: TravelStorage = Depends(get_storage), user_id: str = Depends(get_user_id)) -> list[Reservation]:
    """Reservas activas del usuario (filtrables por estado)."""
    return [with_budget(r) for r in storage.list_reservations(user_id, estado)]


@router.get("/reservas/{reservation_id}", response_model=Reservation)
def get_reservation(reservation_id: str, storage: TravelStorage = Depends(get_storage),
                    user_id: str = Depends(get_user_id)) -> Reservation:
    """Detalle de una reserva."""
    return with_budget(_get_or_404(storage, user_id, reservation_id))


@router.put("/reservas/{reservation_id}/agenda", response_model=Reservation)
def schedule_reservation(reservation_id: str, payload: ScheduleRequest, storage: TravelStorage = Depends(get_storage),
                         user_id: str = Depends(get_user_id)) -> Reservation:
    """Agenda check-in/check-out, horas de llegada/salida y huéspedes. El viaje pasa a ``agendado``."""
    _get_or_404(storage, user_id, reservation_id)
    return with_budget(storage.schedule_reservation(user_id, reservation_id, payload.model_dump(mode="json")))


@router.put("/reservas/{reservation_id}/checklist", response_model=Reservation)
def update_checklist(reservation_id: str, payload: ChecklistUpdate, storage: TravelStorage = Depends(get_storage),
                     user_id: str = Depends(get_user_id)) -> Reservation:
    """Reemplaza el checklist del viaje."""
    _get_or_404(storage, user_id, reservation_id)
    return with_budget(storage.update_checklist(user_id, reservation_id, [i.model_dump() for i in payload.items]))


@router.delete("/reservas/{reservation_id}", status_code=204)
def cancel_reservation(reservation_id: str, storage: TravelStorage = Depends(get_storage),
                       user_id: str = Depends(get_user_id)) -> Response:
    """Cancela una reserva."""
    if not storage.delete_reservation(user_id, reservation_id):
        raise HTTPException(status_code=404, detail="No encontré esa reserva.")
    return Response(status_code=204)


@router.get("/notificaciones", response_model=NotificationList)
def list_notifications(storage: TravelStorage = Depends(get_storage),
                       user_id: str = Depends(get_user_id)) -> NotificationList:
    """Avisos de la campanita: por agendar, viaje próximo o agendado."""
    return notifications(storage.list_reservations(user_id))
