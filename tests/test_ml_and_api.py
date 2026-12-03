"""Pruebas de ViajaIA: NLP (intenciones, entidades, aclaraciones), RN-01 de presupuesto y API.

Ejecutar desde la raíz:  python -m pytest -q
Requiere los modelos entrenados (python -m src.ml_core.train_models).
"""

from __future__ import annotations

import itertools

import pytest
from fastapi.testclient import TestClient

from src.backend.main import app
from src.ml_core.hotel_ranker import ASPECT_WEIGHTS, HotelRanker, lexicon_sentiment
from src.ml_core.nlp_engine import EntityExtractor, NLPEngine
from src.ml_core.recommender import HybridRecommender


@pytest.fixture(scope="module")
def nlp() -> NLPEngine:
    return NLPEngine.load()


@pytest.fixture(scope="module")
def recommender() -> HybridRecommender:
    return HybridRecommender.load()


@pytest.fixture(scope="module")
def ranker() -> HotelRanker:
    return HotelRanker.load()


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


# --------------------------------------------------------------------------
# 1. Clasificación de las 3 intenciones
# --------------------------------------------------------------------------
@pytest.mark.parametrize("message, expected", [
    ("Tengo $800.000 COP para un fin de semana de descanso en la naturaleza", "INTENCION_A"),
    ("No sé a dónde viajar en vacaciones, tengo 2 millones", "INTENCION_A"),
    ("Quiero viajar a un lugar frío en Boyacá", "INTENCION_A"),
    ("¿Qué me recomiendas para un plan de aventura con amigos?", "INTENCION_A"),
    ("Ya voy a Cartagena, ¿qué puedo hacer allá?", "INTENCION_B"),
    ("¿Qué clima hace en Villa de Leyva?", "INTENCION_B"),
    ("¿Cuál es la mejor temporada para ir a Caño Cristales?", "INTENCION_B"),
    ("Qué actividades hay en San Gil", "INTENCION_B"),
    ("Ya voy a Cartagena, recomiéndame los mejores hoteles con $1.200.000 COP", "INTENCION_C"),
    ("¿Dónde me puedo quedar en Salento?", "INTENCION_C"),
    ("Busco hostal barato en Santa Marta para 3 noches", "INTENCION_C"),
    ("Necesito alojamiento en Medellín cerca de El Poblado", "INTENCION_C"),
])
def test_intent_classification(nlp, message, expected):
    intent, confidence, _ = nlp.predict_intent(message)
    assert intent == expected, f"{message!r} -> {intent} ({confidence:.2f})"


# --------------------------------------------------------------------------
# 2. Extracción de entidades
# --------------------------------------------------------------------------
@pytest.mark.parametrize("text, expected", [
    ("Tengo 800 mil para viajar", 800_000),
    ("mi presupuesto es $1.500.000", 1_500_000),
    ("cuento con 2 millones", 2_000_000),
    ("unos 1.5 millones", 1_500_000),
    ("un millón y medio de pesos", 1_500_000),
    ("medio millón nada más", 500_000),
    ("tengo 900k", 900_000),
    ("ochocientos mil pesos", 800_000),
    ("1'800.000 COP", 1_800_000),
    ("Quiero ir a la playa", None),
])
def test_budget_extraction(text, expected):
    assert EntityExtractor.extract_budget(text) == expected


@pytest.mark.parametrize("text, dias, noches", [
    ("un fin de semana en la montaña", 3, 2),
    ("el puente festivo", 3, 2),
    ("5 días de playa", 5, 4),
    ("3 noches en Cartagena", 4, 3),
    ("una semana completa", 7, 6),
    ("dos semanas de vacaciones", 14, 13),
    ("tres días con mi familia", 3, 2),
    ("Quiero ir a la playa", None, None),
])
def test_duration_extraction(text, dias, noches):
    assert EntityExtractor.extract_duration(text) == (dias, noches)


def test_location_and_style_extraction(nlp):
    ext = nlp.extractor
    cafe = ext.extract("Tengo $900.000 COP para un fin de semana de naturaleza en el Eje Cafetero")
    assert cafe.region == "Eje Cafetero" and set(cafe.departamentos_zona) == {"Quindío", "Risaralda", "Caldas"}
    assert "naturaleza" in cafe.estilos
    boyaca = ext.extract("Quiero viajar a un lugar frío en Boyacá")
    assert boyaca.departamento == "Boyacá" and boyaca.destino is None and boyaca.clima_preferido == "frío"
    cartagena = ext.extract("ya voy pa cartagena con mi novia")
    assert cartagena.destino == "Cartagena de Indias" and cartagena.acompanantes == "pareja"
    # "jardín" como palabra común no debe detectarse como el municipio de Jardín.
    assert ext.extract("tengo un jardín muy bonito").destino is None
    assert ext.extract("Quiero ir a Jardín, Antioquia").destino == "Jardín"


# --------------------------------------------------------------------------
# 3. Preguntas aclaratorias (RN-02)
# --------------------------------------------------------------------------
@pytest.mark.parametrize("message, missing", [
    ("Quiero ir a la playa", {"presupuesto", "dias"}),
    ("Quiero viajar a un lugar frío en Boyacá", {"presupuesto", "dias"}),
    ("Tengo 1 millón para viajar", {"dias"}),
    ("Recomiéndame hoteles", {"destino", "presupuesto", "dias"}),
])
def test_clarification_when_data_missing(nlp, message, missing):
    result = nlp.analyze(message)
    assert result["needs_clarification"] is True
    assert set(result["missing"]) == missing
    assert 1 <= len(result["clarification_questions"]) <= 2


def test_no_clarification_when_profile_complete(nlp):
    result = nlp.analyze("Tengo $800.000 COP para un fin de semana de descanso en la naturaleza")
    assert result["intent"] == "INTENCION_A" and result["needs_clarification"] is False


def test_followup_inherits_previous_intent(nlp):
    first = nlp.analyze("Recomiéndame hoteles en Cartagena")
    assert first["intent"] == "INTENCION_C"
    second = nlp.analyze("1.200.000 para 2 noches", first["context"])
    assert second["intent"] == "INTENCION_C" and second["needs_clarification"] is False
    assert second["context"]["destino"] == "Cartagena de Indias"


# --------------------------------------------------------------------------
# 4. RN-01: ninguna recomendación supera el presupuesto
# --------------------------------------------------------------------------
BUDGETS = [150_000, 400_000, 800_000, 1_200_000, 2_000_000, 3_500_000, 6_000_000]
DAYS = [1, 2, 3, 5, 7, 10]
STYLES = [["playa"], ["frío", "cultura"], ["naturaleza", "aventura"], ["descanso"], []]


@pytest.mark.parametrize("budget, days", list(itertools.product(BUDGETS, DAYS)))
def test_recommender_never_exceeds_budget(recommender, budget, days):
    for styles in STYLES:
        result = recommender.recommend({"presupuesto_cop": budget, "dias": days, "estilos": styles})
        assert len(result["items"]) <= 5
        for item in result["items"]:
            assert item["costo_diario_cop"] * days == item["costo_total_cop"] <= budget
            assert 0 <= item["ml_score"] <= 100
            assert item["justificacion"]
        if not result["items"]:
            assert result["min_budget_needed"] > budget


def test_recommender_respects_region_filter(recommender):
    ctx = {"presupuesto_cop": 900_000, "dias": 3, "estilos": ["naturaleza"],
           "region": "Eje Cafetero", "departamentos_zona": ["Quindío", "Risaralda", "Caldas"]}
    items = recommender.recommend(ctx)["items"]
    assert items and all(i["departamento"] in {"Quindío", "Risaralda", "Caldas"} for i in items)


def test_hotel_ranker_never_exceeds_budget(ranker):
    for destino in ranker.hoteles["destino"].unique():
        for budget, nights in itertools.product([200_000, 700_000, 1_200_000, 3_000_000], [1, 2, 4]):
            result = ranker.rank({"destino": destino, "presupuesto_cop": budget, "noches": nights, "dias": nights + 1})
            for item in result["items"]:
                assert item["precio_noche_cop"] * nights == item["costo_total_cop"] <= budget
                assert 0 <= item["ml_score"] <= 100
            scores = [i["ml_score"] for i in result["items"]]
            assert scores == sorted(scores, reverse=True)


def test_weighted_scoring_and_sentiment():
    assert abs(sum(ASPECT_WEIGHTS.values()) - 1.0) < 1e-9
    assert ASPECT_WEIGHTS == {"puntaje_ubicacion": 0.30, "puntaje_calidad_precio": 0.30,
                              "puntaje_servicio": 0.25, "puntaje_limpieza": 0.15}
    assert lexicon_sentiment("El personal es muy amable y todo impecable") > 0.5
    assert lexicon_sentiment("El baño estaba sucio y el servicio pésimo") < 0.5
    assert lexicon_sentiment("La habitación no estaba limpia") < 0.5


# --------------------------------------------------------------------------
# 5. API FastAPI
# --------------------------------------------------------------------------
def test_health(client):
    data = client.get("/api/health").json()
    assert data["status"] == "ok" and all(data["models"].values())
    assert data["datasets"]["destinos"] >= 60 and data["datasets"]["hoteles"] >= 120


def test_chat_cp01_exploration(client):
    response = client.post("/api/chat", json={"message": "Tengo $800.000 COP para un fin de semana de descanso en la naturaleza"})
    data = response.json()
    assert response.status_code == 200 and data["intent"] == "INTENCION_A"
    assert data["context"]["presupuesto_cop"] == 800_000 and "naturaleza" in data["context"]["estilos"]
    assert 1 <= len([c for c in data["cards"] if c["type"] == "destino"]) <= 5
    assert all(card["estimated_cost_cop"] <= 800_000 and card["justification"] for card in data["cards"])


def test_chat_cp02_hotels(client):
    data = client.post("/api/chat", json={
        "message": "Ya voy a Cartagena, recomiéndame los mejores hoteles con $1.200.000 COP para 2 noches"}).json()
    assert data["intent"] == "INTENCION_C" and not data["needs_clarification"]
    assert data["cards"] and all(c["type"] == "hotel" and c["estimated_cost_cop"] <= 1_200_000 for c in data["cards"])
    assert all("Cartagena" in c["subtitle"] for c in data["cards"])
    assert {"ubicación", "limpieza", "calidad-precio"} <= set(data["cards"][0]["metrics"])


def test_chat_cp03_clarification_without_cards(client):
    data = client.post("/api/chat", json={"message": "Quiero ir a la playa"}).json()
    assert data["needs_clarification"] is True and data["cards"] == []
    assert 1 <= len(data["clarification_questions"]) <= 2


def test_chat_multi_turn_context(client):
    first = client.post("/api/chat", json={"message": "Quiero viajar a un lugar frío en Boyacá"}).json()
    assert first["needs_clarification"]
    second = client.post("/api/chat", json={"message": "Tengo 1 millón para 4 días", "context": first["context"]}).json()
    assert not second["needs_clarification"] and second["cards"]
    assert all(c["estimated_cost_cop"] <= 1_000_000 and "Boyacá" in c["subtitle"] for c in second["cards"])


def test_chat_specific_destination_over_budget(client):
    data = client.post("/api/chat", json={"message": "¿Qué hacer en San Andrés con 500 mil por 5 días?"}).json()
    assert data["intent"] == "INTENCION_B"
    assert all(c["estimated_cost_cop"] <= 500_000 for c in data["cards"])
    assert all(c["title"] != "San Andrés" for c in data["cards"])


@pytest.mark.parametrize("payload", [{"message": "   "}, {"message": ""}, {}, {"message": "x" * 700}])
def test_chat_rejects_invalid_messages(client, payload):
    response = client.post("/api/chat", json=payload)
    assert response.status_code == 422 and response.json()["detail"]


def test_destinos_catalog(client):
    data = client.get("/api/destinos", params={"region": "Caribe", "max_costo_diario": 250_000}).json()
    assert data and all(d["region"] == "Caribe" and d["costo_diario_cop"] <= 250_000 for d in data)
    assert len(client.get("/api/destinos").json()) == 100


@pytest.mark.parametrize("message", ["hola", "Buenas tardes", "muchas gracias"])
def test_chat_small_talk_does_not_ask_budget(client, message):
    data = client.post("/api/chat", json={"message": message}).json()
    assert data["cards"] == [] and data["suggestions"]
    assert "presupuesto aproximado" not in data["reply"]


@pytest.mark.parametrize("message", ["quiero ir a Paris con 5 millones", "un plan a Cancún de 5 días"])
def test_chat_foreign_destination_is_rejected(client, message):
    data = client.post("/api/chat", json={"message": message}).json()
    assert data["cards"] == [] and "Colombia" in data["reply"]


def test_chat_greeting_with_data_still_recommends(client):
    data = client.post("/api/chat", json={"message": "hola, tengo 2 millones para 5 días de playa"}).json()
    assert data["cards"]


# --------------------------------------------------------------------------
# Modos rápidos del chat (chips): presupuesto, estimación, gustos y hoteles
# --------------------------------------------------------------------------
def test_mode_budget_assumes_days_and_adds_hotels(client):
    data = client.post("/api/chat", json={"message": "Tengo $1.200.000 COP, ¿qué destinos me recomiendas?"}).json()
    assert data["mode"] == "presupuesto" and not data["needs_clarification"]
    assert data["context"]["dias"] == 3
    assert data["cards"] and all(c["estimated_cost_cop"] <= 1_200_000 for c in data["cards"])
    assert any(c["type"] == "hotel" for c in data["cards"])


def test_mode_estimate_breaks_down_costs(client):
    data = client.post("/api/chat", json={"message": "Quiero ir 4 días a Cartagena, ¿cuánto presupuesto necesito?"}).json()
    assert data["mode"] == "estimacion" and data["cards"][0]["type"] == "destino"
    labels = " ".join(item["label"] for item in data["cards"][0]["cost_breakdown"])
    assert all(word in labels for word in ("Hospedaje", "Alimentación", "Transporte", "Actividades", "Total"))
    total = data["cards"][0]["estimated_cost_cop"]
    assert total == sum(i["value_cop"] for i in data["cards"][0]["cost_breakdown"][:-1])
    assert any(c["type"] == "hotel" for c in data["cards"])


def test_mode_tastes_without_budget(client):
    data = client.post("/api/chat", json={"message": "Busco playa tranquila para ir en pareja, ¿qué me recomiendas?"}).json()
    assert data["mode"] == "gustos" and data["cards"]
    assert all(c["type"] == "destino" and c["remaining_cop"] == 0 for c in data["cards"])


def test_mode_hotels_by_city_without_budget(client):
    data = client.post("/api/chat", json={"message": "Hoteles en Cartagena"}).json()
    assert data["mode"] == "hoteles" and data["cards"]
    assert all(c["type"] == "hotel" and "Cartagena" in c["subtitle"] for c in data["cards"])
    assert all(0 <= c["rating"] <= 5 and c["price_per_night_cop"] > 0 for c in data["cards"])
