"""Esquemas Pydantic de la API de ViajaIA (entrada y salida estrictas)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.ml_core.speech_service import normalize_transcript

IntentCode = Literal["INTENCION_A", "INTENCION_B", "INTENCION_C"]


class TravelContext(BaseModel):
    """Perfil del viajero acumulado durante la conversación (lo guarda el frontend)."""

    model_config = ConfigDict(extra="ignore")

    presupuesto_cop: int | None = Field(None, ge=50_000, le=100_000_000, description="Presupuesto total en COP")
    dias: int | None = Field(None, ge=1, le=60)
    noches: int | None = Field(None, ge=1, le=60)
    destino: str | None = Field(None, max_length=120)
    departamento: str | None = Field(None, max_length=80)
    region: str | None = Field(None, max_length=80)
    departamentos_zona: list[str] | None = None
    estilos: list[str] = Field(default_factory=list, max_length=12)
    clima_preferido: str | None = Field(None, max_length=40)
    acompanantes: str | None = Field(None, max_length=40)
    ultima_intencion: IntentCode | None = None
    turnos: int = Field(0, ge=0)


class ChatRequest(BaseModel):
    """Mensaje del usuario (texto o voz transcrita) + contexto acumulado."""

    message: str = Field(..., min_length=1, max_length=600)
    context: TravelContext = Field(default_factory=TravelContext)
    chat_id: str | None = Field(None, pattern=r"^[A-Za-z0-9_-]{1,64}$",
                                description="Si llega, el turno se guarda en el historial de ese chat")

    @field_validator("message")
    @classmethod
    def sanitize_message(cls, value: str) -> str:
        """Limpia el mensaje y rechaza textos vacíos o solo con espacios."""
        cleaned = normalize_transcript(value)
        if len(cleaned) < 2:
            raise ValueError("El mensaje está vacío. Escribe o dicta tu consulta de viaje.")
        return cleaned


class CostItem(BaseModel):
    """Línea del desglose de presupuesto mostrado en la tarjeta."""

    label: str
    value_cop: int


class RecommendationCard(BaseModel):
    """Tarjeta de destino u hotel recomendada por los modelos de ML."""

    id: int
    type: Literal["destino", "hotel"]
    title: str
    subtitle: str
    image_url: str
    ml_score: float = Field(..., ge=0, le=100)
    estimated_cost_cop: int = Field(..., ge=0)
    budget_cop: int = Field(..., ge=0)
    remaining_cop: int = Field(..., ge=0)
    cost_breakdown: list[CostItem]
    tags: list[str]
    clima: str | None = None
    justification: str
    metrics: dict[str, float] = Field(default_factory=dict)
    actividades: list[str] = Field(default_factory=list)
    mejor_temporada: str | None = None
    highlight_review: str | None = None
    cluster: str | None = None
    rating: float | None = Field(None, ge=0, le=5, description="Calificación 0-5 para mostrar en la tarjeta")
    nights: int | None = None
    days: int | None = None
    price_per_night_cop: int | None = None
    price_per_day_cop: int | None = None


class ChatResponse(BaseModel):
    """Respuesta conversacional con intención detectada, contexto y tarjetas."""

    reply: str
    intent: IntentCode
    intent_label: str
    confidence: float
    needs_clarification: bool
    clarification_questions: list[str]
    cards: list[RecommendationCard]
    context: TravelContext
    entities: dict
    suggestions: list[str]
    mode: str = Field("estandar", description="estandar | presupuesto | estimacion | gustos | hoteles | conversacion")
    chat_id: str | None = None


class DestinoSummary(BaseModel):
    """Resumen de destino para el catálogo de exploración."""

    id: int
    nombre: str
    departamento: str
    region: str
    costo_diario_cop: int
    clima: str
    estilo_tags: list[str]
    imagen_url: str
    mejor_temporada: str


class HealthResponse(BaseModel):
    """Estado del servicio, modelos y datasets cargados."""

    status: Literal["ok", "degradado"]
    models: dict[str, bool]
    datasets: dict[str, int]
    detail: str | None = None
