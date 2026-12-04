"""API REST de ViajaIA (FastAPI).

Ejecutar desde la raíz del repositorio:
    uvicorn src.backend.main:app --reload --port 8000

Endpoints (documentación interactiva en http://localhost:8000/docs):
    GET    /api/health                      Estado de modelos, datasets y base de datos.
    POST   /api/chat                        Turno conversacional (guarda el turno si llega ``chat_id``).
    GET    /api/destinos                    Destinos por región, estilo, costo o presupuesto total.
    GET    /api/hoteles[/{id}]              Hoteles por ciudad, región, precio por noche y estilo.
    GET    /api/presupuesto                 ¿Cuánto necesito? para un destino y N días.
    POST   /api/reservas                    Reservar un hotel.        GET /api/reservas[/{id}]
    PUT    /api/reservas/{id}/agenda        Fechas, horarios y huéspedes (pasa a "agendado").
    PUT    /api/reservas/{id}/checklist     Checklist del viaje.      DELETE /api/reservas/{id}
    GET    /api/notificaciones              Avisos de la campanita.
    GET    /api/chats[/{id}]  PUT /api/chats/{id}  DELETE /api/chats/{id}  DELETE /api/chats
    GET    /api/favoritos  POST /api/favoritos  DELETE /api/favoritos/{clave}
    GET    /api/perfil  PUT /api/perfil  GET /api/sync
"""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "4")

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from src.backend.config import get_settings
from src.backend.routers import catalog, chat, reservations, users
from src.backend.schemas.travel import HealthResponse
from src.backend.services.chat_service import ChatService
from src.backend.storage import TravelStorage
from src.ml_core.hotel_ranker import HotelRanker
from src.ml_core.nlp_engine import NLPEngine
from src.ml_core.recommender import HybridRecommender

logger = logging.getLogger("viajaia")
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

SETTINGS = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Carga una sola vez los modelos ``.joblib``, datasets y la base SQLite al iniciar (sin reentrenar)."""
    app.state.settings = get_settings()
    app.state.storage = TravelStorage(app.state.settings.db_path)
    app.state.service = None
    app.state.load_error = None
    app.state.models_status = {"intent_classifier": False, "recommender": False, "hotel_ranker": False}
    try:
        nlp = NLPEngine.load()
        app.state.models_status["intent_classifier"] = True
        recommender = HybridRecommender.load()
        app.state.models_status["recommender"] = True
        ranker = HotelRanker.load()
        app.state.models_status["hotel_ranker"] = True
        app.state.service = ChatService(nlp, recommender, ranker)
        logger.info("Modelos cargados: %d destinos, %d hoteles. BD: %s", len(recommender.destinos),
                    len(ranker.hoteles), app.state.settings.db_path)
    except FileNotFoundError as exc:
        app.state.load_error = f"Faltan artefactos: {exc.filename}. Ejecuta 'python -m src.ml_core.train_models'."
        logger.error(app.state.load_error)
    yield
    app.state.storage.close()


app = FastAPI(title="ViajaIA API", version="2.0.0", lifespan=lifespan,
              description="Asistente inteligente de turismo multimodal 100% Colombia (COP).")
# 5173 es el puerto oficial de Vite; el regex acepta otros puertos locales si 5173 está ocupado.
app.add_middleware(GZipMiddleware, minimum_size=1000)  # las respuestas con tarjetas pesan; se comprimen
app.add_middleware(CORSMiddleware, allow_origins=SETTINGS.allowed_origins, allow_credentials=False,
                   allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
                   allow_methods=["GET", "POST", "PUT", "DELETE"], allow_headers=["Content-Type", "X-User-Id"])


# ------------------------------- Errores -------------------------------
@app.exception_handler(RequestValidationError)
async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    """Errores de validación Pydantic con mensaje claro en español."""
    messages = [str(err.get("msg", "")).replace("Value error, ", "") for err in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": messages[0] if messages else "Datos inválidos.",
                                                  "errors": messages})


@app.exception_handler(HTTPException)
async def http_error_handler(_: Request, exc: HTTPException) -> JSONResponse:
    """Respuestas HTTP controladas."""
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.exception_handler(Exception)
async def unhandled_error_handler(_: Request, exc: Exception) -> JSONResponse:
    """Captura cualquier fallo interno sin exponer trazas al cliente."""
    logger.exception("Error interno no controlado: %s", exc)
    return JSONResponse(status_code=500, content={"detail": "Tuvimos un problema procesando tu solicitud. "
                                                            "Intenta de nuevo en unos segundos."})


# ------------------------------- Endpoints -------------------------------
@app.get("/api/health", response_model=HealthResponse)
async def health(request: Request) -> HealthResponse:
    """Estado del servicio: modelos cargados y tamaño de los datasets."""
    service = request.app.state.service
    datasets = {"destinos": len(service.destinos), "hoteles": len(service.ranker.hoteles)} if service else {}
    return HealthResponse(status="ok" if service else "degradado", models=request.app.state.models_status,
                          datasets=datasets, detail=request.app.state.load_error)


for module in (chat, catalog, reservations, users):
    app.include_router(module.router)
