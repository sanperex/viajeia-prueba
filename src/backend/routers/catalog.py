"""Catálogo: destinos, hoteles y estimación de presupuesto."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from src.backend.deps import get_service
from src.backend.schemas.travel import DestinoSummary, RecommendationCard
from src.backend.schemas.user import BudgetEstimate
from src.backend.services.chat_service import ChatService
from src.ml_core.text_utils import normalize_text, split_pipe

router = APIRouter(prefix="/api", tags=["catálogo"])


@router.get("/destinos", response_model=list[DestinoSummary])
def list_destinos(region: str | None = Query(None, max_length=40),
                  departamento: str | None = Query(None, max_length=60),
                  max_costo_diario: int | None = Query(None, ge=50_000, le=5_000_000),
                  estilo: str | None = Query(None, max_length=30, description="playa, cultura, aventura…"),
                  presupuesto: int | None = Query(None, ge=50_000, le=100_000_000, description="Total COP por persona"),
                  dias: int = Query(3, ge=1, le=60, description="Días del viaje (con `presupuesto`)"),
                  q: str | None = Query(None, max_length=60),
                  limit: int = Query(100, ge=1, le=100),
                  service: ChatService = Depends(get_service)) -> list[DestinoSummary]:
    """Destinos con filtros por región, departamento, costo diario, estilo, texto o presupuesto total.

    Con ``presupuesto`` solo se devuelven destinos donde ``costo_diario * dias <= presupuesto`` (RN-01).
    """
    df = service.destinos
    if region:
        df = df[df["region"].map(normalize_text) == normalize_text(region)]
    if departamento:
        df = df[df["departamento"].map(normalize_text) == normalize_text(departamento)]
    if max_costo_diario:
        df = df[df["costo_diario_cop"] <= max_costo_diario]
    if presupuesto:
        df = df[df["costo_diario_cop"] * dias <= presupuesto]
    if estilo:
        df = df[df["estilo_tags"].map(normalize_text).str.contains(normalize_text(estilo), regex=False)]
    if q:
        needle = normalize_text(q)
        df = df[(df["nombre"] + " " + df["estilo_tags"] + " " + df["descripcion"]).map(normalize_text).str.contains(needle, regex=False)]
    return [DestinoSummary(id=int(r.id), nombre=r.nombre, departamento=r.departamento, region=r.region,
                           costo_diario_cop=int(r.costo_diario_cop), clima=r.clima,
                           estilo_tags=split_pipe(r.estilo_tags), imagen_url=r.imagen_url,
                           mejor_temporada=r.mejor_temporada)
            for r in df.head(limit).itertuples()]


@router.get("/hoteles", response_model=list[RecommendationCard])
def list_hoteles(destino: str | None = Query(None, max_length=60, description="Ej: cartagena"),
                 departamento: str | None = Query(None, max_length=60),
                 region: str | None = Query(None, max_length=40, description="Caribe, Andina, Pacífico…"),
                 max_precio_noche: int | None = Query(None, ge=20_000, le=20_000_000),
                 estilo: str | None = Query(None, max_length=30, description="desayuno incluido, familiar, playa…"),
                 noches: int = Query(2, ge=1, le=60),
                 limit: int = Query(20, ge=1, le=60),
                 service: ChatService = Depends(get_service)) -> list[RecommendationCard]:
    """Hoteles por ciudad o región, precio y estilo, ordenados por el puntaje del ranker (aspectos + sentimiento)."""
    return service.browse_hotels(destino, departamento, region, max_precio_noche, estilo, noches, limit)


@router.get("/hoteles/{hotel_id}", response_model=RecommendationCard)
def get_hotel(hotel_id: int, noches: int = Query(2, ge=1, le=60),
              service: ChatService = Depends(get_service)) -> RecommendationCard:
    """Ficha de un hotel."""
    card = service.hotel_card(hotel_id, noches)
    if not card:
        raise HTTPException(status_code=404, detail="No encontré ese hotel.")
    return card


@router.get("/presupuesto", response_model=BudgetEstimate)
def estimate_budget(destino: str = Query(..., min_length=2, max_length=60, description="Ej: Cartagena"),
                    dias: int = Query(3, ge=1, le=60),
                    service: ChatService = Depends(get_service)) -> BudgetEstimate:
    """¿Cuánto necesito? Desglose por persona: hospedaje, alimentación, transporte local y actividades."""
    name = service.resolve_destino(destino)
    if not name:
        raise HTTPException(status_code=404, detail=f"No tengo '{destino}' en mi catálogo de Colombia.")
    est = service.estimate_trip(name, dias)
    return BudgetEstimate(**{k: v for k, v in est.items() if k != "cards"})
