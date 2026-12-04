"""Pruebas de reconocimiento de destinos (texto y voz) y de preferencias del perfil en el chat."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.backend.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def chat(client, message: str, context: dict | None = None, user: str = "pruebas-destinos") -> dict:
    response = client.post("/api/chat", json={"message": message, "context": context or {}}, headers={"X-User-Id": user})
    assert response.status_code == 200
    return response.json()


@pytest.mark.parametrize("message", [
    "Medellín", "Quiero ir a Medellín", "quiero viajar a medellin",
    "Tengo 2 millones para 4 días en Medellín", "¿Qué hacer en Medellín?",
])
def test_medellin_shows_medellin_not_other_cities(client, message):
    data = chat(client, message)
    assert data["context"]["destino"] == "Medellín"
    assert data["cards"], "debe mostrar el destino y sus hoteles"
    assert all("Cartagena" not in card["title"] for card in data["cards"])
    assert data["cards"][0]["title"] == "Medellín"
    assert any(card["type"] == "hotel" and "Medellín" in card["subtitle"] for card in data["cards"])


def test_changing_city_replaces_previous_one(client):
    first = chat(client, "Hoteles en Cartagena")
    second = chat(client, "Medellín", first["context"])
    assert second["context"]["destino"] == "Medellín"
    assert all("Cartagena" not in card["subtitle"] for card in second["cards"] if card["type"] == "hotel")


@pytest.mark.parametrize("spoken, expected", [
    ("hoteles en cartajena", "Cartagena de Indias"), ("quiero ir a medeyin", "Medellín"),
    ("quiero conocer villa de leiva", "Villa de Leyva"), ("viaje a barichra", "Barichara"),
    ("hoteles en santa martha", "Santa Marta"),
])
def test_voice_and_typo_tolerance(client, spoken, expected):
    assert chat(client, spoken)["context"]["destino"] == expected


def test_no_invented_destination_for_generic_text(client):
    assert chat(client, "quiero playa con mi pareja")["context"].get("destino") is None


def test_new_destinations_have_hotels(client):
    data = client.get("/api/hoteles", params={"destino": "Bahía Málaga"}).json()
    assert len(data) >= 2
    assert chat(client, "Hoteles en Hacienda Nápoles")["context"]["destino"] == "Hacienda Nápoles (Puerto Triunfo)"


def test_saved_preferences_reach_the_chat(client):
    user = "pruebas-perfil"
    prefs = {"presupuesto_cop": 2_000_000, "clima": "cálido", "estilos": ["playa", "descanso"], "acompanantes": "pareja"}
    saved = client.put("/api/perfil", json={"preferencias": prefs}, headers={"X-User-Id": user})
    assert saved.status_code == 200 and saved.json()["preferencias"]["estilos"] == ["playa", "descanso"]
    # Persisten: una lectura nueva devuelve lo mismo.
    assert client.get("/api/perfil", headers={"X-User-Id": user}).json()["preferencias"]["presupuesto_cop"] == 2_000_000

    data = chat(client, "Quiero viajar 4 días, ¿a dónde voy?", user=user)
    ctx = data["context"]
    assert ctx["presupuesto_cop"] == 2_000_000 and ctx["acompanantes"] == "pareja"
    assert {"playa", "descanso"} <= set(ctx["estilos"])
    destinos = [c for c in data["cards"] if c["type"] == "destino"]
    assert destinos and all(c["estimated_cost_cop"] <= 2_000_000 for c in destinos)


def test_chat_wins_over_profile(client):
    user = "pruebas-perfil-2"
    client.put("/api/perfil", json={"preferencias": {"presupuesto_cop": 3_000_000}}, headers={"X-User-Id": user})
    data = chat(client, "Tengo 800 mil para un fin de semana", user=user)
    assert data["context"]["presupuesto_cop"] == 800_000


def test_what_to_do_lists_more_activities(client):
    reply = chat(client, "¿Qué hacer en Medellín?")["reply"]
    imperdibles = reply.split("Imperdibles: ")[1].split(". La mejor temporada")[0].split(", ")
    assert len(imperdibles) == 8 and "Pueblito Paisa en el cerro Nutibara" in imperdibles
    short = chat(client, "Medellín")["reply"].split("Imperdibles: ")[1].split(". La mejor temporada")[0].split(", ")
    assert len(short) == 4
