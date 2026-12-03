# ViajaIA — Asistente Inteligente de Turismo Multimodal 🇨🇴

Asistente conversacional (texto y voz) que recomienda destinos y hoteles **100% de Colombia**, con precios en **pesos colombianos (COP)** y modelos de Machine Learning reales. Nunca recomienda algo que supere tu presupuesto.

- **NLP**: clasificador de intenciones (TF-IDF + Regresión Logística) y extractor de entidades en español colombiano ("800 mil", "2 palos", "fin de semana", "Eje Cafetero"...).
- **Recomendador híbrido**: TF-IDF + similitud coseno + clústeres K-Means + filtro estricto de presupuesto.
- **Ranking de hoteles**: sentimiento de reseñas + puntaje ponderado (Ubicación 30%, Calidad-precio 30%, Servicio 25%, Limpieza 15%).
- **Interfaz**: React + Tailwind, voz `es-CO` con onda de audio, modo manos libres, historial en el navegador.

## Requisitos

- Python 3.11 o superior (probado con 3.12)
- Node.js 18 o superior (probado con 24)
- Navegador Chrome o Edge para la voz

## Instalación (una sola vez)

Desde la raíz del repositorio, en PowerShell:

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```

```powershell
npm --prefix src/frontend install
```

Los datasets y modelos ya vienen generados. Para reconstruirlos:

```powershell
.venv\Scripts\python -m src.ml_core.build_datasets
```

```powershell
.venv\Scripts\python -m src.ml_core.train_models
```

## Levantar la aplicación

**Atajo en Windows:** doble clic en `iniciar.bat`. Instala lo que falte, abre el backend y el frontend en dos ventanas y abre el navegador.

Manual:

Abre **dos terminales** en la raíz del repositorio.

**Terminal 1 — Backend (FastAPI en el puerto 8000):**

```powershell
.venv\Scripts\python -m uvicorn src.backend.main:app --reload --port 8000
```

**Terminal 2 — Frontend (Vite en el puerto 5173):**

```powershell
npm --prefix src/frontend run dev
```

Abre <http://localhost:5173>. Si el backend está apagado, la interfaz lo avisa; reservas, favoritos y borrados se guardan en el navegador y se envían solos al reconectar.
Documentación interactiva de la API: <http://localhost:8000/docs>.

**Configuración (opcional):** copia `.env.example` como `.env` (backend) y `src/frontend/.env.example` como `src/frontend/.env` (URL del backend y usuario).

**Datos de ejemplo:** `.venv\Scripts\python -m src.backend.seed` crea para el usuario `demo` un perfil, un chat, 2 reservas (una agendada) y 2 favoritos. `--reset` los vuelve a cargar.

### Probar el flujo de punta a punta

1. Chip **Hoteles por ciudad** → envía "Hoteles en Cartagena".
2. Toca un hotel → **Reservar este hotel** → el botón cambia a "Tu reservación ha sido reservada" y la campanita sube a 1.
3. Campanita → elige fechas, horas y huéspedes → **Guardar agenda** → ventana "¡Viaje agendado!".
4. **Ver Mis viajes** → aparece el viaje con presupuesto, checklist y "Retomar chat".
5. Sidebar → papelera de un chat → se borra solo ese.
6. Prueba los otros chips: "Tengo presupuesto", "¿Cuánto necesito?" y "Por mis gustos".

## Pruebas

```powershell
.venv\Scripts\python -m pytest -q
```

116 pruebas: las 3 intenciones, los 4 modos del chat, extracción de presupuesto y días, preguntas aclaratorias, RN-01, catálogo, reservas (doble clic, validación de fechas, agenda, checklist), notificaciones, chats (borrado individual y total), favoritos, perfil y aislamiento entre usuarios. Usan una base SQLite temporal.

## Endpoints

| Método | Ruta | Qué hace |
|---|---|---|
| GET | `/api/health` | Estado de los modelos y tamaño de los datasets |
| POST | `/api/chat` | `{ message, context, chat_id? }` → respuesta, intención, `mode`, tarjetas y contexto. Con `chat_id` guarda el turno |
| GET | `/api/destinos` | Filtros `region`, `departamento`, `max_costo_diario`, `estilo`, `presupuesto` + `dias`, `q`, `limit` |
| GET | `/api/hoteles` · `/api/hoteles/{id}` | Hoteles por `destino`, `departamento`, `region`, `max_precio_noche`, `estilo`, `noches` |
| GET | `/api/presupuesto?destino=&dias=` | ¿Cuánto necesito? Hospedaje, alimentación, transporte, actividades y hoteles sugeridos |
| POST / GET | `/api/reservas` · `/api/reservas/{id}` | Reservar un hotel (409 si ya está reservado) y listar reservas |
| PUT | `/api/reservas/{id}/agenda` | Check-in/out, horas de llegada/salida y huéspedes → estado `agendado` |
| PUT · DELETE | `/api/reservas/{id}/checklist` · `/api/reservas/{id}` | Checklist del viaje · cancelar |
| GET | `/api/notificaciones` | Avisos de la campanita (por agendar, viaje próximo) |
| GET · PUT · DELETE | `/api/chats` · `/api/chats/{id}` | Listar, ver, guardar y borrar un chat; `DELETE /api/chats` limpia todo |
| GET · POST · DELETE | `/api/favoritos` · `/api/favoritos/{clave}` | Destinos u hoteles guardados |
| GET · PUT | `/api/perfil` | Nombre, preferencias, viajes, favoritos y resumen |
| GET | `/api/sync` | Perfil + chats en una llamada (carga inicial) |

Todas las rutas de usuario leen la cabecera `X-User-Id` (por defecto `demo`).

Ejemplo:

```json
POST /api/chat
{ "message": "Tengo $900.000 COP para un fin de semana de naturaleza en el Eje Cafetero", "context": {} }
```

## Flujo conversacional

1. El mensaje (escrito o dictado) llega a `/api/chat`.
2. `nlp_engine` detecta la intención y extrae presupuesto, días, destino, estilo y acompañantes.
3. Si falta presupuesto o días, responde con 1 o 2 preguntas cortas y sin tarjetas.
4. Con el perfil completo:
   - **Intención A (Exploración)** → `recommender` devuelve el Top 5 de destinos.
   - **Intención B (Búsqueda específica)** → información del destino y si cabe en el presupuesto, más alternativas parecidas.
   - **Intención C (Hospedaje)** → `hotel_ranker` devuelve el Top 5 de hoteles.
5. El frontend guarda el contexto y lo reenvía en cada turno.

## Estructura

```text
data/processed/     destinos_colombia.csv (100) y hoteles_colombia.csv (201)
models/             artefactos .joblib + metrics.json
notebooks/          entrenamiento_modelos.ipynb
src/ml_core/        build_datasets, train_models, nlp_engine, recommender, hotel_ranker, speech_service
src/backend/        main.py, config.py, storage.py (SQLite), deps.py, seed.py
                    routers/ (chat, catalog, reservations, users), schemas/ (travel, user)
                    services/ (chat_service, trips_service)
src/frontend/src/   App.jsx, store/TravelStore.jsx, services/travelApi.js
                    components/{layout,chat,cards,booking,notifications,profile,ui}
tests/              test_ml_and_api.py, test_user_api.py, conftest.py
docs/               CONSTITUTION, PROJECT_SPEC, PLAN, TASKS
```

## Limitaciones conocidas

- **Datos de demostración**: los nombres de destinos y hoteles son reales, pero los precios, puntajes y reseñas de hoteles son **sintéticos** (generados con semilla fija). No son opiniones reales.
- Los costos de destinos son estimados por persona (alojamiento medio, comida y transporte local); no incluyen tiquetes hasta el destino.
- El corpus de intenciones y de sentimiento se generó con plantillas; las métricas del hold-out son altas por eso. El set escrito a mano es la mejor referencia.
- El dictado por voz depende del navegador (Chrome/Edge) y de conexión a internet.
- Fotos: Unsplash. Varias fotos representan la región, no el sitio exacto.
- Las reservas son de demostración: no hay pago ni conexión con los hoteles.
- No hay login: el usuario se identifica con `X-User-Id` (`VITE_USER_ID`). Lo que se borre sin conexión se aplica al reconectar; si se edita lo mismo en dos navegadores, gana el último que sincroniza.

## Autores

Emanuel Ocampo Tobón y Santiago Pérez Calle.
