# ViajaIA — resumen vivo

**Qué es:** asistente de turismo 100% Colombia (COP). Chat por texto y voz que recomienda destinos y hoteles con ML real.

**Cómo se corre (desde la raíz):**
- Backend: `.venv\Scripts\python -m uvicorn src.backend.main:app --reload --port 8000`
- Frontend: `npm --prefix src/frontend run dev` (http://localhost:5173)
- Pruebas: `.venv\Scripts\python -m pytest -q`
- Rehacer datos/modelos: `python -m src.ml_core.build_datasets` y `python -m src.ml_core.train_models`

**Piezas:**
- `src/ml_core/nlp_engine.py` intención (TF-IDF + LogReg) + NER (gazetteer + regex) + aclaraciones.
- `src/ml_core/recommender.py` TF-IDF + coseno + K-Means (k por silhouette) + filtro RN-01.
- `src/ml_core/hotel_ranker.py` sentimiento (modelo 70% + léxico 30%) + pesos 30/30/25/15.
- `src/backend/services/chat_service.py` orquesta por intención A/B/C + modos; `routers/` (chat, catalog, reservations, users); `storage.py` SQLite; `seed.py` datos demo (`python -m src.backend.seed`). Decisión: `.claude/decisiones/003-sqlite-y-outbox.md`.
- `src/frontend/src/App.jsx` vistas (tarjetas al centro) + `components/chat/ChatPanel.jsx` chat plegable a la derecha; `store/TravelStore.jsx` reservas/favoritos/perfil; componentes en `components/{layout,chat,cards,booking,notifications,profile,ui}`. Guía: `.claude/docs/frontend-reservas.md`.

**Estado (2026-12-03):** funcional. 132 pruebas pasan. Catálogo: 118 destinos, 314 hoteles (ampliación en `src/ml_core/catalog_extra.py`, al final para no cambiar ids). El chat completa el contexto con las preferencias del perfil (`routers/chat.py::with_profile_defaults`); nombrar un destino lo fija (A→B) y hay corrección difusa de nombres para voz/typos. Backend completo con SQLite (reservas, agenda, chats, favoritos, perfil, notificaciones). Frontend blanco + pastel conectado con cola offline. Falta probar el dictado con micrófono real (T05) y la entrega final (T09).

Despliegue: `render.yaml` (Blueprint de Render: `viajaia-api` + `viajaia`). Guía: `.claude/docs/despliegue-render.md`.

Docs rectores: `docs/` (guía de estudio: `docs/GUIA_DEL_PROYECTO.md`). Bitácora: `.claude/registro/BITACORA.md`. Decisiones: `.claude/decisiones/`.
