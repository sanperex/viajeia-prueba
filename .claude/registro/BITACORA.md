# Bitácora

## 2026-12-01
**Qué se hizo:** implementación completa de ViajaIA en 5 fases.
1. Datasets: `build_datasets.py` → 100 destinos reales (28 departamentos) y 201 hoteles. Fotos reales de Unsplash.
2. ML: `nlp_engine`, `recommender`, `hotel_ranker`, `train_models.py`, notebook. Modelos en `models/` + `metrics.json`.
3. Backend FastAPI: `main.py`, `schemas/travel.py`, `services/chat_service.py`, `speech_service.py`.
4. Frontend premium: App, Sidebar, RecommendationCard, VoiceControls, ChatMessage, WelcomeScreen, `travelApi.js` sin mocks.
5. Pruebas: `tests/test_ml_and_api.py` (93 pasan). Docs: README, TASKS, registro de cambios en CONSTITUTION/PLAN/SPEC.

**Archivos tocados:** `src/**`, `data/processed/*.csv`, `models/*`, `notebooks/entrenamiento_modelos.ipynb`, `tests/`, `docs/*.md`, `README.md`, `requirements.txt`, `pytest.ini`, `.claude/`.

**Qué falta:**
- Probar dictado por voz con micrófono real en Chrome/Edge (CP-04).
- T09 entrega final (demo y evidencias).
- Opcional: reemplazar datos sintéticos de hoteles por datos reales si aparece una fuente abierta.

## 2026-12-02
**Qué se hizo:** revisión punta a punta (backend + frontend en navegador). Flujos A, B y aclaración OK. Build de producción OK.
- Arreglo: "hola"/"gracias" ya no piden presupuesto; responden saludo con chips.
- Arreglo: destinos fuera de Colombia (París, Cancún, Miami…) se rechazan con mensaje claro.
- 6 pruebas nuevas → 99 pasan.

**Archivos tocados:** `src/backend/services/chat_service.py` (`_shortcut_reply`, `FOREIGN_PLACES`), `tests/test_ml_and_api.py`, `.claude/CLAUDE.md`.

**Qué falta:** probar dictado con micrófono real (T05) y entrega final (T09).

## 2026-12-03
**Qué se hizo:** rediseño blanco + pastel, flujo de reservas y 4 modos de chat.
- Backend: modos `presupuesto`, `estimacion`, `gustos`, `hoteles` en `chat_service.py` (`_detect_mode`). Tarjetas con `rating`, `price_per_night_cop`, `nights`, `days`. Respuesta con `mode`. 4 pruebas nuevas → 103 pasan.
- Frontend modular: `components/{layout,chat,cards,booking,notifications,profile,ui}`, estado global en `store/TravelStore.jsx` (reservas, favoritos, perfil en LocalStorage).
- Hotel → modal → "Reservar este hotel" → botón verde "Tu reservación ha sido reservada". Campanita con badge → agendar fechas/horarios → modal de resumen → "Mis viajes".
- Sidebar: borrar un chat (papelera) + "Limpiar historial" con confirmación. Vista "Mis viajes": perfil, historial, favoritos, preferencias (se mandan como contexto inicial de cada chat nuevo).
- Se quitó el modo oscuro (la identidad ahora es blanco + pastel).
- Revisado en navegador: reservar, agendar, resumen, Mis viajes, favoritos, borrar chat, móvil. Sin errores de consola.

**Archivos tocados:** `src/backend/services/chat_service.py`, `src/backend/schemas/travel.py`, `tests/test_ml_and_api.py`, `src/frontend/{tailwind.config.js,index.html}`, `src/frontend/src/**`.

**Qué falta:** probar dictado con micrófono real (T05), entrega final (T09). Las reservas son de demostración (solo LocalStorage, sin backend).

## 2026-12-03 (tarde)
**Qué se hizo:** backend completo con persistencia y frontend conectado.
- SQLite (`src/backend/storage.py`) para chats, reservas, agenda, checklist, favoritos y perfil, por usuario (`X-User-Id`).
- Routers nuevos: `chat`, `catalog` (`/api/hoteles`, `/api/presupuesto`, filtros de `/api/destinos`), `reservations` (+ `/api/notificaciones`), `users` (chats, favoritos, perfil, `/api/sync`). `main.py` solo arma la app.
- `hotel_ranker.browse()` reutiliza el puntaje del ranking para el catálogo. `chat_service.estimate_trip()` se usa en el chat y en `/api/presupuesto`.
- `.env.example` (raíz y frontend), `config.py` lee `.env` sin dependencias. `seed.py` crea datos demo.
- Frontend: `TravelStore` maneja chats + reservas + favoritos + perfil; cola offline (outbox) que se reenvía al reconectar; migra datos viejos de LocalStorage.
- Mis viajes: resumen (próximo viaje, total), checklist por viaje, "Retomar chat". Etiquetas: Desayuno incluido, Cerca del centro, Ideal pareja/familia.
- Ficha actualizada: PROJECT_SPEC (alcance, flujo, persistencia, v1.2), PLAN (persistencia), README (endpoints, seed, prueba E2E).
- 116 pruebas pasan. Probado en navegador: sync con servidor, agenda, chat guardado, modo offline y reconexión.

**Archivos tocados:** `src/backend/{config,storage,deps,seed}.py`, `src/backend/routers/*`, `src/backend/schemas/user.py`, `src/backend/services/trips_service.py`, `src/backend/main.py`, `src/ml_core/hotel_ranker.py`, `tests/{conftest,test_user_api}.py`, `src/frontend/src/**`, `docs/*`, `README.md`, `.env.example`, `.gitignore`.

**Qué falta:** micrófono real (T05), entrega final (T09). Sin login real (usuario por cabecera).

## 2026-12-04
**Qué se hizo:** chat en panel derecho plegable y micrófono más robusto.
- `ChatPanel.jsx` nuevo: conversación + caja de texto a la derecha. En pantalla grande empuja el contenido; en celular se abre encima. Botón "Chat / Guardar chat" en el encabezado; el estado se recuerda (`viajaia.chatOpen`).
- Centro: tarjetas de la respuesta elegida ("Resultados para…"). En el panel cada respuesta tiene "Ver N tarjetas". En celular el panel se cierra al enviar.
- Micrófono: pide permiso con `getUserMedia` antes del dictado (errores claros: permiso, sin micrófono, ocupado por otra app), avisa en Brave/Opera/Electron/panel de Claude, prueba es-CO → es-419 → es-ES, libera el micrófono si falla.
- Chips de modos ahora bajan de línea.

**Archivos tocados:** `src/frontend/src/App.jsx`, `components/chat/{ChatPanel,ChatMessage,ChatComposer,VoiceControls,QuickModes}.jsx`, `components/layout/Header.jsx`.

**Qué falta:** probar el dictado con micrófono real en Chrome o Edge (T05); el panel del navegador de Claude bloquea el micrófono.

## 2026-12-04 (despliegue)
**Qué se hizo:** guía para desplegar en Render (backend Web Service + frontend Static Site, variables, CORS, límites del plan gratis).
**Archivos tocados:** `.claude/docs/despliegue-render.md`, `.claude/CLAUDE.md`.
**Qué falta:** hacer commit y push de los cambios del panel del chat y del micrófono; crear los servicios en Render.

## 2026-12-04 (render.yaml)
**Qué se hizo:** Blueprint `render.yaml`: backend Python (free, virginia, seed al arrancar, health `/api/health`) y frontend estático (`src/frontend`, `npm ci`, Node 22, rewrite a `index.html`). Filtros de build para que cada uno se despliegue solo cuando cambian sus archivos.
**Archivos tocados:** `render.yaml`, `.claude/docs/despliegue-render.md`, `.claude/CLAUDE.md`.
**Qué falta:** commit + push y aplicar el Blueprint en Render; ajustar URLs si Render agrega sufijo.
