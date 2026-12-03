"""Pruebas de catálogo, reservas, agenda, notificaciones, chats, favoritos y perfil."""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from src.backend.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def user(name: str) -> dict:
    return {"X-User-Id": name}


def schedule(days_from_now: int = 5, nights: int = 3, guests: int = 2) -> dict:
    start = date.today() + timedelta(days=days_from_now)
    return {"check_in": start.isoformat(), "check_out": (start + timedelta(days=nights)).isoformat(),
            "hora_llegada": "15:00", "hora_salida": "11:30", "huespedes": guests}


# ------------------------------ Catálogo ------------------------------
def test_hotels_by_city_and_price(client):
    data = client.get("/api/hoteles", params={"destino": "cartagena", "max_precio_noche": 600_000}).json()
    assert data and all("Cartagena" in h["subtitle"] and h["price_per_night_cop"] <= 600_000 for h in data)
    assert all(0 <= h["rating"] <= 5 for h in data)


def test_hotels_by_region_and_style(client):
    data = client.get("/api/hoteles", params={"region": "Caribe", "estilo": "desayuno incluido"}).json()
    assert data and all("desayuno incluido" in h["tags"] for h in data)
    assert client.get("/api/hoteles/1").json()["id"] == 1
    assert client.get("/api/hoteles/99999").status_code == 404


def test_destinations_by_budget_and_style(client):
    data = client.get("/api/destinos", params={"presupuesto": 900_000, "dias": 3, "estilo": "playa"}).json()
    assert data and all(d["costo_diario_cop"] * 3 <= 900_000 and "playa" in d["estilo_tags"] for d in data)


def test_budget_estimate_endpoint(client):
    data = client.get("/api/presupuesto", params={"destino": "Cartagena", "dias": 4}).json()
    assert data["destino"] == "Cartagena de Indias" and data["dias"] == 4 and data["noches"] == 3
    assert data["total_cop"] == sum(i["value_cop"] for i in data["desglose"]) and len(data["desglose"]) == 4
    assert client.get("/api/presupuesto", params={"destino": "Paris"}).status_code == 404


# ------------------------------ Reservas ------------------------------
def test_reservation_flow_end_to_end(client):
    h = user("flujo")
    created = client.post("/api/reservas", json={"hotel_id": 1, "noches": 2, "id": "res-1"}, headers=h)
    assert created.status_code == 201 and created.json()["status"] == "reservado"
    assert created.json()["hotel"]["title"] and created.json()["checklist"]
    # Doble clic: misma id -> misma reserva; otra reserva del mismo hotel -> 409.
    assert client.post("/api/reservas", json={"hotel_id": 1, "id": "res-1"}, headers=h).status_code == 200
    assert client.post("/api/reservas", json={"hotel_id": 1}, headers=h).status_code == 409

    notes = client.get("/api/notificaciones", headers=h).json()
    assert notes["pendientes"] == 1 and notes["items"][0]["tipo"] == "agendar"

    scheduled = client.put("/api/reservas/res-1/agenda", json=schedule(nights=3, guests=3), headers=h).json()
    price = created.json()["hotel"]["price_per_night_cop"]
    assert scheduled["status"] == "agendado"
    assert scheduled["presupuesto"] == {"noches": 3, "habitaciones": 2, "total_cop": price * 3 * 2}
    assert client.get("/api/notificaciones", headers=h).json()["items"][0]["tipo"] == "proximo"

    profile = client.get("/api/perfil", headers=h).json()
    assert profile["resumen"]["agendados"] == 1 and profile["resumen"]["proximo_viaje"]["id"] == "res-1"

    checklist = [{**item, "done": True} for item in scheduled["checklist"]]
    updated = client.put("/api/reservas/res-1/checklist", json={"items": checklist}, headers=h).json()
    assert all(i["done"] for i in updated["checklist"])

    assert client.delete("/api/reservas/res-1", headers=h).status_code == 204
    assert client.get("/api/reservas", headers=h).json() == []


@pytest.mark.parametrize("bad", [
    schedule(days_from_now=-2),                                   # en el pasado
    {**schedule(), "check_out": schedule()["check_in"]},          # salida = entrada
    {**schedule(), "hora_llegada": "25:00"},                      # hora inválida
    {**schedule(), "huespedes": 0},
])
def test_schedule_validation(client, bad):
    h = user("validacion")
    client.post("/api/reservas", json={"hotel_id": 2, "id": "res-v"}, headers=h)
    response = client.put("/api/reservas/res-v/agenda", json=bad, headers=h)
    assert response.status_code == 422 and response.json()["detail"]


def test_reservation_errors(client):
    assert client.post("/api/reservas", json={"hotel_id": 99999}, headers=user("e")).status_code == 404
    assert client.put("/api/reservas/nope/agenda", json=schedule(), headers=user("e")).status_code == 404
    assert client.get("/api/reservas", headers=user("bad id!")).status_code == 400


def test_users_are_isolated(client):
    client.post("/api/reservas", json={"hotel_id": 3}, headers=user("ana"))
    assert client.get("/api/reservas", headers=user("luis")).json() == []


# ------------------------------ Chats ------------------------------
def test_chat_turns_are_saved_and_deleted_one_by_one(client):
    h = user("chats")
    client.post("/api/chat", json={"message": "Hoteles en Cartagena", "chat_id": "c1"}, headers=h)
    client.post("/api/chat", json={"message": "Tengo 2 millones para 5 días de playa", "chat_id": "c2"}, headers=h)
    second = client.post("/api/chat", json={"message": "Algo más económico", "chat_id": "c2",
                                            "context": {"presupuesto_cop": 2_000_000, "dias": 5}}, headers=h)
    assert second.json()["chat_id"] == "c2"
    chats = client.get("/api/chats", headers=h).json()
    assert {c["id"] for c in chats} == {"c1", "c2"}
    detail = client.get("/api/chats/c2", headers=h).json()
    assert detail["message_count"] == 4 and detail["title"].startswith("Tengo 2 millones")
    assert [m["role"] for m in detail["messages"]] == ["user", "assistant", "user", "assistant"]

    assert client.delete("/api/chats/c1", headers=h).status_code == 204
    assert [c["id"] for c in client.get("/api/chats", headers=h).json()] == ["c2"]
    assert client.delete("/api/chats/c1", headers=h).status_code == 404

    client.put("/api/chats/c3", json={"title": "Offline", "messages": [{"id": "m", "role": "user", "text": "hola"}]}, headers=h)
    assert len(client.get("/api/chats", headers=h).json()) == 2
    assert client.delete("/api/chats", headers=h).status_code == 204
    assert client.get("/api/chats", headers=h).json() == []


# ------------------------------ Favoritos y perfil ------------------------------
def test_favorites_and_profile(client):
    h = user("perfil")
    card = {"id": 1, "type": "destino", "title": "Cartagena de Indias", "subtitle": "Bolívar · Caribe"}
    assert client.post("/api/favoritos", json={"card": card}, headers=h).json()["key"] == "destino-1"
    assert len(client.get("/api/favoritos", headers=h).json()) == 1

    prefs = {"presupuesto_cop": 1_500_000, "clima": "cálido", "estilos": ["playa"], "acompanantes": "pareja"}
    profile = client.put("/api/perfil", json={"nombre": "Ana", "preferencias": prefs}, headers=h).json()
    assert profile["nombre"] == "Ana" and profile["preferencias"] == prefs and profile["resumen"]["favoritos"] == 1
    assert client.put("/api/perfil", json={"preferencias": {"clima": "lluvioso"}}, headers=h).status_code == 422

    assert client.delete("/api/favoritos/destino-1", headers=h).status_code == 204
    state = client.get("/api/sync", headers=h).json()
    assert state["perfil"]["favoritos"] == [] and state["chats"] == []
