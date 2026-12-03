"""Esquemas Pydantic de reservas, agenda, chats, favoritos, notificaciones y perfil."""

from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from src.backend.schemas.travel import CostItem, RecommendationCard

ID_PATTERN = r"^[A-Za-z0-9_-]{1,64}$"
TIME_PATTERN = r"^([01]\d|2[0-3]):[0-5]\d$"


# ------------------------------ Reservas ------------------------------
class Schedule(BaseModel):
    """Fechas de entrada/salida, horarios y huéspedes."""

    check_in: date
    check_out: date
    hora_llegada: str = Field("15:00", pattern=TIME_PATTERN, description="HH:MM (24 h)")
    hora_salida: str = Field("12:00", pattern=TIME_PATTERN, description="HH:MM (24 h)")
    huespedes: int = Field(2, ge=1, le=10)

    @model_validator(mode="after")
    def check_dates(self) -> "Schedule":
        """El check-out debe ser después del check-in y la estadía no puede pasar de 60 noches."""
        if self.check_out <= self.check_in:
            raise ValueError("La fecha de salida debe ser posterior a la de entrada.")
        if (self.check_out - self.check_in).days > 60:
            raise ValueError("La estadía máxima es de 60 noches.")
        return self


class ScheduleRequest(Schedule):
    """Agenda enviada por el usuario: no se permiten fechas pasadas."""

    @field_validator("check_in")
    @classmethod
    def not_in_past(cls, value: date) -> date:
        """Evita agendar en el pasado."""
        if value < date.today():
            raise ValueError("La fecha de entrada no puede estar en el pasado.")
        return value


class ChecklistItem(BaseModel):
    """Ítem del checklist de viaje."""

    id: str = Field(..., pattern=ID_PATTERN)
    text: str = Field(..., min_length=1, max_length=80)
    done: bool = False


class ChecklistUpdate(BaseModel):
    """Checklist completo que reemplaza al anterior."""

    items: list[ChecklistItem] = Field(..., max_length=30)


class ReservationCreate(BaseModel):
    """Reserva sobre un hotel del catálogo. El servidor arma la ficha desde el dataset."""

    hotel_id: int = Field(..., ge=1)
    noches: int = Field(2, ge=1, le=60)
    chat_id: str | None = Field(None, pattern=ID_PATTERN)
    id: str | None = Field(None, pattern=ID_PATTERN, description="Id generado en el navegador (sincronización)")
    created_at: int | None = Field(None, ge=0)


class BudgetSummary(BaseModel):
    """Presupuesto estimado del hospedaje."""

    noches: int
    habitaciones: int
    total_cop: int


class Reservation(BaseModel):
    """Reserva guardada en el historial del usuario."""

    id: str
    hotel_id: int
    hotel: dict[str, Any]
    status: Literal["reservado", "agendado"]
    schedule: Schedule | None = None
    checklist: list[ChecklistItem]
    chat_id: str | None = None
    created_at: int
    scheduled_at: int | None = None
    updated_at: int
    presupuesto: BudgetSummary


class Notification(BaseModel):
    """Aviso de la campanita."""

    id: str
    tipo: Literal["agendar", "proximo", "confirmado"]
    reservation_id: str
    titulo: str
    mensaje: str


class NotificationList(BaseModel):
    """Avisos y cuántos requieren acción."""

    pendientes: int
    reservas_activas: int
    items: list[Notification]


# ------------------------------ Chats ------------------------------
class ChatUpsert(BaseModel):
    """Chat completo enviado por el navegador (crear o reemplazar)."""

    title: str = Field(..., min_length=1, max_length=120)
    messages: list[dict[str, Any]] = Field(default_factory=list, max_length=400)
    context: dict[str, Any] = Field(default_factory=dict)
    updated_at: int | None = Field(None, ge=0)


class ChatSummary(BaseModel):
    """Chat en la lista del sidebar."""

    id: str
    title: str
    created_at: int
    updated_at: int
    message_count: int
    preview: str = ""


class ChatDetail(BaseModel):
    """Chat con todos sus mensajes."""

    id: str
    title: str
    created_at: int
    updated_at: int
    message_count: int
    messages: list[dict[str, Any]]
    context: dict[str, Any]


# ------------------------------ Favoritos y perfil ------------------------------
class SavedCard(BaseModel):
    """Datos mínimos de una tarjeta guardada."""

    model_config = ConfigDict(extra="ignore")

    id: int
    type: Literal["destino", "hotel"]
    title: str = Field(..., max_length=160)
    subtitle: str = Field("", max_length=160)
    image_url: str = Field("", max_length=500)
    rating: float | None = None
    tags: list[str] = Field(default_factory=list, max_length=12)
    clima: str | None = None
    price_per_night_cop: int | None = None
    price_per_day_cop: int | None = None
    nights: int | None = None
    days: int | None = None
    estimated_cost_cop: int | None = None


class FavoriteIn(BaseModel):
    """Favorito a guardar."""

    card: SavedCard


class Favorite(BaseModel):
    """Favorito guardado."""

    key: str
    card: SavedCard
    saved_at: int


class Preferences(BaseModel):
    """Preferencias que la IA usa como contexto inicial."""

    presupuesto_cop: int | None = Field(None, ge=50_000, le=100_000_000)
    clima: Literal["", "cálido", "templado", "frío"] = ""
    estilos: list[str] = Field(default_factory=list, max_length=12)
    acompanantes: Literal["", "solo", "pareja", "familia", "amigos"] = ""


class ProfileUpdate(BaseModel):
    """Cambios del perfil (todo opcional)."""

    nombre: str | None = Field(None, min_length=1, max_length=40)
    preferencias: Preferences | None = None


class ProfileSummary(BaseModel):
    """Números del perfil del viajero."""

    reservas: int
    agendados: int
    favoritos: int
    chats: int
    presupuesto_total_cop: int
    proximo_viaje: Reservation | None = None


class Profile(BaseModel):
    """Vista de usuario: perfil, viajes, favoritos y resumen."""

    nombre: str
    preferencias: Preferences
    resumen: ProfileSummary
    viajes: list[Reservation]
    favoritos: list[Favorite]


class SyncState(BaseModel):
    """Todo el estado del usuario en una sola llamada (carga inicial del frontend)."""

    perfil: Profile
    chats: list[ChatDetail]


# ------------------------------ Catálogo ------------------------------
class BudgetEstimate(BaseModel):
    """Cuánto cuesta ir a un destino N días."""

    destino: str
    departamento: str
    region: str
    dias: int
    noches: int
    costo_diario_cop: int
    desglose: list[CostItem]
    total_cop: int
    nota: str
    hoteles: list[RecommendationCard]
