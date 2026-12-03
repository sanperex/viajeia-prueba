"""Persistencia de datos del viajero en SQLite: chats, reservas, favoritos y perfil.

Cada fila pertenece a un ``user_id`` (cabecera ``X-User-Id``). Los objetos anidados
(mensajes, contexto, agenda, checklist, tarjetas) se guardan como JSON.
Los tiempos se guardan en milisegundos (igual que ``Date.now()`` en el navegador).
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, preferences TEXT NOT NULL, created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS chats (
    id TEXT NOT NULL, user_id TEXT NOT NULL, title TEXT NOT NULL, context TEXT NOT NULL, messages TEXT NOT NULL,
    created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL, PRIMARY KEY (user_id, id)
);
CREATE TABLE IF NOT EXISTS reservations (
    id TEXT NOT NULL, user_id TEXT NOT NULL, hotel_id INTEGER NOT NULL, hotel TEXT NOT NULL, status TEXT NOT NULL,
    schedule TEXT, checklist TEXT NOT NULL, chat_id TEXT, created_at INTEGER NOT NULL, scheduled_at INTEGER,
    updated_at INTEGER NOT NULL, PRIMARY KEY (user_id, id)
);
CREATE TABLE IF NOT EXISTS favorites (
    user_id TEXT NOT NULL, key TEXT NOT NULL, card TEXT NOT NULL, saved_at INTEGER NOT NULL, PRIMARY KEY (user_id, key)
);
"""

DEFAULT_PREFERENCES = {"presupuesto_cop": None, "clima": "", "estilos": [], "acompanantes": ""}
NEW_CHAT_TITLE = "Nuevo viaje"


def now_ms() -> int:
    """Hora actual en milisegundos."""
    return int(time.time() * 1000)


def new_id() -> str:
    """Identificador corto y único."""
    return uuid.uuid4().hex[:16]


class TravelStorage:
    """Repositorio SQLite seguro para hilos (FastAPI atiende endpoints síncronos en un pool)."""

    def __init__(self, db_path: Path):
        """Crea la carpeta y las tablas si no existen."""
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock, self._conn:
            self._conn.executescript(SCHEMA)

    def close(self) -> None:
        """Cierra la conexión."""
        self._conn.close()

    def _query(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        with self._lock:
            return self._conn.execute(sql, params).fetchall()

    def _execute(self, sql: str, params: tuple = ()) -> int:
        with self._lock, self._conn:
            return self._conn.execute(sql, params).rowcount

    # ------------------------------ Perfil ------------------------------
    def get_profile(self, user_id: str) -> dict[str, Any]:
        """Perfil del usuario; si no existe se crea con valores por defecto."""
        rows = self._query("SELECT * FROM users WHERE id = ?", (user_id,))
        if not rows:
            self._execute("INSERT OR IGNORE INTO users VALUES (?, ?, ?, ?)",
                          (user_id, "Viajero", json.dumps(DEFAULT_PREFERENCES), now_ms()))
            rows = self._query("SELECT * FROM users WHERE id = ?", (user_id,))
        row = rows[0]
        return {"nombre": row["name"], "preferencias": {**DEFAULT_PREFERENCES, **json.loads(row["preferences"])},
                "creado_en": row["created_at"]}

    def update_profile(self, user_id: str, nombre: str | None = None, preferencias: dict | None = None) -> dict[str, Any]:
        """Actualiza nombre y/o preferencias (solo lo que llegue)."""
        current = self.get_profile(user_id)
        name = nombre if nombre is not None else current["nombre"]
        prefs = {**current["preferencias"], **(preferencias or {})}
        self._execute("UPDATE users SET name = ?, preferences = ? WHERE id = ?",
                      (name, json.dumps(prefs, ensure_ascii=False), user_id))
        return self.get_profile(user_id)

    # ------------------------------ Chats ------------------------------
    @staticmethod
    def _chat(row: sqlite3.Row, full: bool = True) -> dict[str, Any]:
        messages = json.loads(row["messages"])
        chat = {"id": row["id"], "title": row["title"], "created_at": row["created_at"],
                "updated_at": row["updated_at"], "message_count": len(messages)}
        if full:
            chat.update(messages=messages, context=json.loads(row["context"]))
        else:
            last = next((m for m in reversed(messages) if m.get("text")), None)
            chat["preview"] = (last or {}).get("text", "")[:120]
        return chat

    def list_chats(self, user_id: str, full: bool = False) -> list[dict[str, Any]]:
        """Chats del usuario, del más reciente al más antiguo."""
        rows = self._query("SELECT * FROM chats WHERE user_id = ? ORDER BY updated_at DESC", (user_id,))
        return [self._chat(r, full) for r in rows]

    def get_chat(self, user_id: str, chat_id: str) -> dict[str, Any] | None:
        """Un chat completo o ``None``."""
        rows = self._query("SELECT * FROM chats WHERE user_id = ? AND id = ?", (user_id, chat_id))
        return self._chat(rows[0]) if rows else None

    def upsert_chat(self, user_id: str, chat_id: str, title: str, messages: list, context: dict,
                    updated_at: int | None = None) -> dict[str, Any]:
        """Crea o reemplaza un chat completo (sincronización desde el navegador)."""
        stamp = updated_at or now_ms()
        self._execute(
            """INSERT INTO chats VALUES (?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(user_id, id) DO UPDATE SET title = excluded.title, context = excluded.context,
               messages = excluded.messages, updated_at = excluded.updated_at""",
            (chat_id, user_id, title, json.dumps(context, ensure_ascii=False), json.dumps(messages, ensure_ascii=False),
             stamp, stamp))
        return self.get_chat(user_id, chat_id)

    def append_turn(self, user_id: str, chat_id: str, user_text: str, assistant: dict[str, Any],
                    context: dict) -> dict[str, Any]:
        """Agrega el turno (usuario + asistente) al chat; lo crea si no existe."""
        chat = self.get_chat(user_id, chat_id)
        messages = chat["messages"] if chat else []
        title = chat["title"] if chat and chat["title"] != NEW_CHAT_TITLE else user_text[:48]
        messages = [m for m in messages if m.get("role") != "error"]
        messages += [{"id": new_id(), "role": "user", "text": user_text}, {"id": new_id(), **assistant}]
        return self.upsert_chat(user_id, chat_id, title, messages, context)

    def delete_chat(self, user_id: str, chat_id: str) -> bool:
        """Borra solo ese chat."""
        return self._execute("DELETE FROM chats WHERE user_id = ? AND id = ?", (user_id, chat_id)) > 0

    def clear_chats(self, user_id: str) -> int:
        """Borra todo el historial de chats (no toca reservas ni favoritos)."""
        return self._execute("DELETE FROM chats WHERE user_id = ?", (user_id,))

    # ------------------------------ Reservas ------------------------------
    @staticmethod
    def _reservation(row: sqlite3.Row) -> dict[str, Any]:
        return {"id": row["id"], "hotel_id": row["hotel_id"], "hotel": json.loads(row["hotel"]), "status": row["status"],
                "schedule": json.loads(row["schedule"]) if row["schedule"] else None,
                "checklist": json.loads(row["checklist"]), "chat_id": row["chat_id"], "created_at": row["created_at"],
                "scheduled_at": row["scheduled_at"], "updated_at": row["updated_at"]}

    def list_reservations(self, user_id: str, status: str | None = None) -> list[dict[str, Any]]:
        """Reservas del usuario (opcionalmente filtradas por estado)."""
        sql, params = "SELECT * FROM reservations WHERE user_id = ?", [user_id]
        if status:
            sql, params = sql + " AND status = ?", params + [status]
        return [self._reservation(r) for r in self._query(sql + " ORDER BY created_at DESC", tuple(params))]

    def get_reservation(self, user_id: str, reservation_id: str) -> dict[str, Any] | None:
        """Una reserva o ``None``."""
        rows = self._query("SELECT * FROM reservations WHERE user_id = ? AND id = ?", (user_id, reservation_id))
        return self._reservation(rows[0]) if rows else None

    def find_reservation_by_hotel(self, user_id: str, hotel_id: int) -> dict[str, Any] | None:
        """Reserva activa del mismo hotel (para evitar duplicados)."""
        rows = self._query("SELECT * FROM reservations WHERE user_id = ? AND hotel_id = ?", (user_id, hotel_id))
        return self._reservation(rows[0]) if rows else None

    def create_reservation(self, user_id: str, hotel: dict[str, Any], checklist: list[dict], chat_id: str | None = None,
                           reservation_id: str | None = None, created_at: int | None = None) -> dict[str, Any]:
        """Registra una reserva en estado ``reservado``."""
        rid, stamp = reservation_id or new_id(), created_at or now_ms()
        self._execute("INSERT INTO reservations VALUES (?, ?, ?, ?, 'reservado', NULL, ?, ?, ?, NULL, ?)",
                      (rid, user_id, int(hotel["id"]), json.dumps(hotel, ensure_ascii=False),
                       json.dumps(checklist, ensure_ascii=False), chat_id, stamp, now_ms()))
        return self.get_reservation(user_id, rid)

    def schedule_reservation(self, user_id: str, reservation_id: str, schedule: dict[str, Any]) -> dict[str, Any] | None:
        """Guarda fechas y horarios; la reserva pasa a ``agendado``."""
        stamp = now_ms()
        changed = self._execute(
            "UPDATE reservations SET schedule = ?, status = 'agendado', scheduled_at = ?, updated_at = ? "
            "WHERE user_id = ? AND id = ?", (json.dumps(schedule), stamp, stamp, user_id, reservation_id))
        return self.get_reservation(user_id, reservation_id) if changed else None

    def update_checklist(self, user_id: str, reservation_id: str, checklist: list[dict]) -> dict[str, Any] | None:
        """Reemplaza el checklist del viaje."""
        changed = self._execute("UPDATE reservations SET checklist = ?, updated_at = ? WHERE user_id = ? AND id = ?",
                                (json.dumps(checklist, ensure_ascii=False), now_ms(), user_id, reservation_id))
        return self.get_reservation(user_id, reservation_id) if changed else None

    def delete_reservation(self, user_id: str, reservation_id: str) -> bool:
        """Cancela (borra) una reserva."""
        return self._execute("DELETE FROM reservations WHERE user_id = ? AND id = ?", (user_id, reservation_id)) > 0

    # ------------------------------ Favoritos ------------------------------
    def list_favorites(self, user_id: str) -> list[dict[str, Any]]:
        """Destinos u hoteles guardados."""
        rows = self._query("SELECT * FROM favorites WHERE user_id = ? ORDER BY saved_at DESC", (user_id,))
        return [{"key": r["key"], "card": json.loads(r["card"]), "saved_at": r["saved_at"]} for r in rows]

    def add_favorite(self, user_id: str, key: str, card: dict[str, Any]) -> dict[str, Any]:
        """Guarda (o actualiza) un favorito."""
        stamp = now_ms()
        self._execute("INSERT INTO favorites VALUES (?, ?, ?, ?) ON CONFLICT(user_id, key) DO UPDATE SET card = excluded.card",
                      (user_id, key, json.dumps(card, ensure_ascii=False), stamp))
        return {"key": key, "card": card, "saved_at": stamp}

    def delete_favorite(self, user_id: str, key: str) -> bool:
        """Quita un favorito."""
        return self._execute("DELETE FROM favorites WHERE user_id = ? AND key = ?", (user_id, key)) > 0
