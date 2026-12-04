# Guía de repaso de ViajaIA

Esta guía explica, con palabras sencillas, **qué es ViajaIA, cómo está armado, para qué sirve cada archivo y qué herramientas usa**. Sirve para estudiar el proyecto, prepararse para una sustentación o retomar el código después de un tiempo.

> Al final hay un **glosario** y unas **preguntas de repaso** para practicar.

---

## 1. ¿Qué es ViajaIA?

Es un **asistente de turismo 100% colombiano**. La persona le habla (por texto o por voz) y el asistente:

1. **Entiende** lo que pide: su presupuesto en pesos, cuántos días tiene, a dónde quiere ir, qué le gusta (playa, montaña, cultura…) y con quién viaja.
2. **Recomienda destinos** que caben en su presupuesto, usando Machine Learning.
3. **Recomienda hoteles** ordenados por calidad, precio y lo que dicen las reseñas.
4. Deja **reservar**, **agendar fechas**, guardar **favoritos** y tener un **perfil** con sus gustos, que la IA usa en todos los chats.

**Regla de oro (RN-01):** nunca se recomienda algo que se pase del presupuesto del usuario.
**Regla de las preguntas (RN-02):** si faltan datos, el asistente hace como máximo 2 preguntas cortas.

Datos actuales: **118 destinos** en 28 departamentos y **314 hoteles**. Los lugares son reales; los precios, puntajes y reseñas son **de demostración** (sintéticos).

---

## 2. Cómo se enciende

Todo se corre desde la carpeta raíz del proyecto.

| Qué | Comando | Dirección |
|---|---|---|
| Todo de una vez (Windows) | doble clic en `iniciar.bat` | abre el navegador solo |
| Backend (API) | `.venv\Scripts\python -m uvicorn src.backend.main:app --reload --port 8000` | http://localhost:8000/docs |
| Frontend (pantalla) | `npm --prefix src/frontend run dev` | http://localhost:5173 |
| Pruebas automáticas | `.venv\Scripts\python -m pytest -q` | — |
| Rehacer los datos | `python -m src.ml_core.build_datasets` | — |
| Reentrenar los modelos | `python -m src.ml_core.train_models` | — |
| Cargar datos de ejemplo | `python -m src.backend.seed` | — |

`http://localhost:8000/docs` muestra la documentación interactiva de la API (la genera FastAPI sola) y permite probar cada endpoint.

---

## 3. La arquitectura en una imagen

```
 ┌─────────────────────────── NAVEGADOR (Frontend) ───────────────────────────┐
 │  React + Tailwind                                                          │
 │  Chat (texto / voz) · Tarjetas · Mis viajes · Reservas · Notificaciones    │
 │  La voz se convierte en texto aquí (Web Speech API, es-CO)                 │
 └───────────────────────────────┬────────────────────────────────────────────┘
                                 │  HTTP + JSON  (fetch a http://localhost:8000/api/...)
 ┌───────────────────────────────▼────────────── BACKEND (FastAPI) ───────────┐
 │  routers/  → reciben la petición y validan con Pydantic (schemas/)         │
 │  services/ → chat_service orquesta los 3 modelos de ML                     │
 │  storage.py→ guarda chats, reservas, favoritos y perfil en SQLite          │
 └───────────────┬───────────────────────────────────────┬────────────────────┘
                 │                                       │
 ┌───────────────▼──────────── ML (src/ml_core) ─┐  ┌────▼──────────────────┐
 │ 1. NLP: intención + entidades                 │  │ data/app/viajaia.db   │
 │ 2. Recomendador de destinos                   │  │ (SQLite)              │
 │ 3. Ranking de hoteles con sentimiento         │  └───────────────────────┘
 │ Lee: data/processed/*.csv y models/*.joblib   │
 └───────────────────────────────────────────────┘
```

### El viaje de un mensaje (paso a paso)

Ejemplo: el usuario escribe **"Tengo 2 millones para 4 días en Medellín"**.

1. **Frontend** (`App.jsx`): arma el *contexto* (lo que ya sabe del viaje + las preferencias del perfil) y llama `POST /api/chat`.
2. **Router** (`routers/chat.py`): valida los datos y **completa el contexto con el perfil guardado** (presupuesto, clima, estilos, acompañantes) si el chat todavía no los tiene.
3. **NLP** (`nlp_engine.py`):
   - **Intención:** clasifica el mensaje en A (explorar), B (destino concreto) o C (hotel).
   - **Entidades:** saca presupuesto = 2.000.000, días = 4, destino = Medellín.
   - Como nombró un destino concreto, se trata como búsqueda específica (B).
4. **Servicio** (`chat_service.py`): con intención B describe Medellín, verifica si le alcanza la plata (RN-01), busca hoteles que quepan y planes cercanos del mismo departamento.
5. **Respuesta:** texto + tarjetas (destinos y hoteles) + sugerencias. Si llega `chat_id`, el turno se guarda en SQLite.
6. **Frontend**: pinta la respuesta, las tarjetas y, si está en modo manos libres, la lee en voz alta.

---

## 4. Herramientas que usamos (y por qué)

### Backend y Machine Learning (Python)

| Herramienta | Para qué la usamos |
|---|---|
| **Python 3** | Lenguaje del backend y de los modelos. |
| **FastAPI** | Framework para crear la API REST. Es rápido, valida datos solo y genera la documentación `/docs`. |
| **Uvicorn** | Servidor que ejecuta la app de FastAPI. `--reload` la reinicia al guardar cambios. |
| **Pydantic** | Define la "forma" de los datos (esquemas). Si llega algo inválido, responde un error claro (422). |
| **scikit-learn** | Librería de Machine Learning: TF-IDF, Regresión Logística, K-Means, silhouette, métricas. |
| **pandas** | Manejo de tablas (los CSV de destinos y hoteles). |
| **NumPy / SciPy** | Cálculos numéricos y matrices dispersas (las que produce TF-IDF). |
| **joblib** | Guarda y carga los modelos entrenados (`.joblib`) para no reentrenar cada vez. |
| **SQLite** (`sqlite3`, viene con Python) | Base de datos en un solo archivo para chats, reservas, favoritos y perfil. |
| **difflib** (viene con Python) | Corrige nombres mal escritos o mal dictados ("cartajena" → Cartagena). |
| **pytest + httpx** | Pruebas automáticas; `TestClient` llama la API como si fuera el navegador. |

### Frontend (JavaScript)

| Herramienta | Para qué la usamos |
|---|---|
| **React 18** | Librería para construir la interfaz con componentes. |
| **Vite** | Servidor de desarrollo rápido y empaquetador (`npm run build`). |
| **Tailwind CSS 3** | Estilos con clases utilitarias (`rounded-2xl`, `bg-cielo-600`…). La paleta propia está en `tailwind.config.js`. |
| **PostCSS + Autoprefixer** | Procesan el CSS de Tailwind y lo hacen compatible con todos los navegadores. |
| **lucide-react** | Íconos (brújula, maleta, micrófono…). |
| **Web Speech API** | Del navegador: convierte voz a texto (`SpeechRecognition`, `es-CO`) y texto a voz (`speechSynthesis`). El audio no sale del navegador. |
| **LocalStorage** | Guarda una copia en el navegador para que la app funcione aunque el backend esté apagado. |

---

## 5. Para qué sirve cada archivo

### Raíz del proyecto

| Archivo | Para qué sirve |
|---|---|
| `README.md` | Presentación del proyecto e instrucciones generales. |
| `iniciar.bat` | Prepara todo la primera vez (entorno, dependencias, modelos) y abre backend + frontend. |
| `requirements.txt` | Lista de librerías de Python con su versión exacta. |
| `pytest.ini` | Configuración de las pruebas. |
| `.env.example` | Ejemplo de variables de entorno del backend (ruta de la BD, CORS, usuario por defecto). |
| `.gitignore` / `.gitattributes` | Qué no se sube a Git y cómo se manejan los saltos de línea. |
| `.vscode/settings.json` | Ajustes del editor para este proyecto. |

### `docs/` — documentos rectores

| Archivo | Para qué sirve |
|---|---|
| `CONSTITUTION.md` | Principios y reglas que no se negocian (solo Colombia, COP, presupuesto respetado…). |
| `PROJECT_SPEC.md` | Especificación: qué debe hacer el sistema, requisitos y reglas de negocio. |
| `PLAN.md` | Plan técnico: arquitectura, módulos y decisiones. |
| `TASKS.md` | Lista de tareas para construir el proyecto y cómo verificar cada una. |
| `GUIA_DEL_PROYECTO.md` | Esta guía de repaso. |

### `data/` — datos

| Archivo | Para qué sirve |
|---|---|
| `processed/destinos_colombia.csv` | 118 destinos: departamento, región, costo diario, clima, estilos, descripción, actividades, temporada, imagen. |
| `processed/hoteles_colombia.csv` | 314 hoteles: destino, precio por noche, puntajes (servicio, ubicación, limpieza, calidad-precio), reseñas y etiquetas. |
| `app/viajaia.db` | Base SQLite con los datos del usuario (se crea sola; no se sube a Git). |
| `raw/` | Carpeta reservada para datos crudos. |

### `models/` — modelos entrenados

| Archivo | Qué contiene |
|---|---|
| `intent_classifier.joblib` | Clasificador de intenciones A/B/C. |
| `recommender.joblib` | Vectorizador TF-IDF, matriz de destinos y modelo K-Means del recomendador. |
| `sentiment_model.joblib` | Clasificador de sentimiento de reseñas. |
| `hotel_ranker.joblib` | Datos precalculados del ranking de hoteles (sentimiento de cada hotel, TF-IDF). |
| `metrics.json` | Métricas del último entrenamiento (accuracy, F1, silhouette…). |

### `src/ml_core/` — Machine Learning

| Archivo | Para qué sirve |
|---|---|
| `build_datasets.py` | Genera los dos CSV de forma reproducible (semilla fija): destinos, hoteles, precios, puntajes y reseñas. |
| `catalog_extra.py` | Ampliación del catálogo: destinos nuevos, más hoteles y más actividades. Se agrega **al final** para no cambiar los `id` existentes (las reservas guardadas dependen de ellos). |
| `text_utils.py` | Normaliza texto (minúsculas, sin tildes) y tiene las *stopwords* en español. Define dónde están `data/` y `models/`. |
| `nlp_engine.py` | **Módulo 1 – NLP.** Clasificador de intención, extractor de entidades (presupuesto, días, destino, estilos, clima, acompañantes), corrección de nombres por similitud, fusión de contexto y preguntas de aclaración. |
| `recommender.py` | **Módulo 2 – Recomendador.** TF-IDF + similitud coseno + K-Means. Filtra por presupuesto (RN-01) y por zona, y explica por qué recomienda cada destino. |
| `hotel_ranker.py` | **Módulo 3 – Ranking de hoteles.** Sentimiento de reseñas + puntaje ponderado de aspectos + relevancia, con filtro de presupuesto. |
| `speech_service.py` | **Módulo 4 – Voz (servidor).** Limpia el texto que llega del dictado ("pesos colombianos" → COP, "signo pesos" → $). |
| `train_models.py` | Entrena los 3 modelos, mide su calidad y guarda los `.joblib` y `metrics.json`. |

### `src/backend/` — API

| Archivo | Para qué sirve |
|---|---|
| `main.py` | Crea la app FastAPI: carga los modelos una sola vez al iniciar, configura CORS y compresión GZip, maneja errores y expone `/api/health`. |
| `config.py` | Lee la configuración de variables de entorno / `.env`. |
| `deps.py` | "Dependencias" de FastAPI: entrega el servicio de ML, la base de datos y el usuario actual (cabecera `X-User-Id`). |
| `storage.py` | Todo lo de SQLite: tablas `users`, `chats`, `reservations`, `favorites` y sus consultas. |
| `seed.py` | Carga datos de ejemplo para el usuario `demo`. |
| `schemas/travel.py` | Esquemas del chat y del catálogo (`TravelContext`, `ChatRequest`, `ChatResponse`, `RecommendationCard`…). |
| `schemas/user.py` | Esquemas de reservas, agenda, checklist, chats guardados, favoritos, perfil y preferencias. |
| `services/chat_service.py` | **El cerebro de la conversación.** Según la intención y el "modo" (presupuesto, estimación, gustos, hoteles) decide qué responder y arma las tarjetas. |
| `services/trips_service.py` | Lógica de viajes: presupuesto del hospedaje, checklist, notificaciones y resumen del perfil. |
| `routers/chat.py` | `POST /api/chat`. Completa el contexto con las preferencias del perfil y guarda el turno. |
| `routers/catalog.py` | Catálogo: listar destinos y hoteles con filtros y estimar presupuesto. |
| `routers/reservations.py` | Reservar, agendar fechas, checklist, cancelar y notificaciones. |
| `routers/users.py` | Chats guardados, favoritos, perfil y sincronización inicial (`/api/sync`). |

### `src/frontend/` — interfaz

| Archivo | Para qué sirve |
|---|---|
| `index.html` | Página base donde React se monta. |
| `package.json` | Dependencias y comandos (`dev`, `build`, `preview`). |
| `vite.config.js` | Configuración de Vite. |
| `tailwind.config.js` | Paleta propia (`cielo`, `menta`, `durazno`, `pizarra`), fuentes, sombras y animaciones. |
| `postcss.config.js` | Activa Tailwind y Autoprefixer. |
| `src/main.jsx` | Punto de entrada: monta `<App/>` dentro del `TravelStoreProvider`. |
| `src/index.css` | Estilos base y clases reutilizables (`.surface`, `.btn-primary`, `.chip`, `.field`…). |
| `src/App.jsx` | Pantalla principal: chat, envío de mensajes, cambio entre "chat" y "Mis viajes", modales. |
| `src/store/TravelStore.jsx` | Estado global: chats, reservas, favoritos y perfil. Funciona *offline first* con una **cola (outbox)** que reenvía los cambios cuando vuelve la conexión. |
| `src/services/travelApi.js` | Cliente HTTP: todas las llamadas a la API en un solo lugar. |
| `src/hooks/usePersistentState.js` | Igual que `useState`, pero guardando en LocalStorage. |
| `src/utils/format.js` | Formatos: pesos colombianos, fechas, iniciales, ids. |

**Componentes (`src/components/`)**

| Carpeta / archivo | Para qué sirve |
|---|---|
| `layout/Sidebar.jsx` | Barra lateral: nuevo chat, Mis viajes, buscador y chats agrupados por fecha. |
| `layout/Header.jsx` | Encabezado: título, lo que la IA entendió del viaje, estado de conexión, campanita y perfil. |
| `chat/WelcomeScreen.jsx` | Portada: foto, destinos populares, gustos guardados y modos de planear. |
| `chat/ChatMessage.jsx` | Burbujas del chat: resalta montos, muestra "Imperdibles" como lista, copiar/escuchar y tarjetas. |
| `chat/ChatComposer.jsx` | Caja de texto + micrófono + enviar. |
| `chat/QuickModes.jsx` | Los 4 modos rápidos (presupuesto, ¿cuánto necesito?, gustos, hoteles). |
| `chat/VoiceControls.jsx` | Dictado por voz y lectura en voz alta (Web Speech API). |
| `cards/RecommendationCard.jsx` | Tarjeta de destino u hotel: foto, % de afinidad, calificación, precio y etiquetas. |
| `booking/HotelDetailModal.jsx` | Detalle del hotel y botón de reservar. |
| `booking/DestinationDetailModal.jsx` | Detalle del destino, costos y actividades. |
| `booking/ScheduleForm.jsx` | Formulario de fechas, horas y huéspedes. |
| `booking/TripSummaryModal.jsx` | Resumen del viaje agendado. |
| `notifications/NotificationBell.jsx` | Campanita con avisos (por agendar, próximo viaje, confirmado). |
| `profile/ProfileView.jsx` | "Mis viajes": perfil, historial de reservas, favoritos y **preferencias** (presupuesto, clima, estilos, acompañantes). |
| `ui/Modal.jsx` | Ventana modal reutilizable y accesible. |

### `tests/` — pruebas automáticas (132)

| Archivo | Qué prueba |
|---|---|
| `conftest.py` | Usa una base SQLite temporal para no tocar los datos reales. |
| `test_ml_and_api.py` | Modelos de ML, extracción de entidades, reglas de negocio y el endpoint del chat. |
| `test_user_api.py` | Catálogo, reservas, agenda, notificaciones, chats, favoritos y perfil. |
| `test_destinos_y_perfil.py` | Que "Medellín" muestre Medellín (no Cartagena), la tolerancia a errores de voz, los destinos nuevos y que las preferencias guardadas lleguen al chat. |

### Otros

| Archivo | Para qué sirve |
|---|---|
| `notebooks/entrenamiento_modelos.ipynb` | Cuaderno Jupyter para explorar los datos y el entrenamiento paso a paso. |
| `.claude/` | Notas de trabajo con IA: resumen vivo (`CLAUDE.md`), decisiones técnicas (`decisiones/`), bitácora (`registro/`) y configuración para levantar los servidores (`launch.json`). |

---

## 6. Los modelos de Machine Learning explicados

### 6.1 NLP: ¿qué quiere el usuario? (`nlp_engine.py`)

**a) Clasificación de intención**

| Intención | Significa | Ejemplo |
|---|---|---|
| A – Exploración | No sabe a dónde ir | "Tengo 1 millón, ¿a dónde voy?" |
| B – Búsqueda específica | Ya eligió destino | "¿Qué hacer en Medellín?" |
| C – Plan cerrado / Hospedaje | Busca dónde dormir | "Hoteles en Cartagena" |

- Se entrena con un **corpus sintético** de 4.200 frases en español colombiano hechas con plantillas.
- El texto se convierte en números con **TF-IDF** de palabras (1–2) y de caracteres (2–5). Los n-gramas de caracteres hacen al modelo resistente a errores y a la falta de tildes.
- Un clasificador de **Regresión Logística** decide la intención y da su **confianza**.
- Regla práctica: si el mensaje nombra un destino concreto, se trata como B.

**b) Extracción de entidades (NER)**
- **Gazetteer** (diccionario de lugares): nombres y alias de los 118 destinos, departamentos y zonas ("eje cafetero", "la costa").
- **Expresiones regulares** para dinero colombiano: "800 mil", "$1.500.000", "2 palos", "un millón y medio", "900k".
- Duración: "fin de semana" = 3 días, "una semana" = 7.
- Léxicos de estilos, clima y acompañantes.
- **Corrección por similitud** (`difflib`, ≥ 84% de parecido) para errores de voz o de escritura.

**c) Contexto y aclaraciones**
- Cada mensaje se **fusiona** con lo que ya se sabía (si cambia de ciudad, se reemplaza la anterior).
- Si falta algo, se hacen máximo **2 preguntas** (RN-02).

### 6.2 Recomendador de destinos (`recommender.py`)

1. **TF-IDF + similitud coseno**: el perfil del viajero (sus gustos y mensaje) se compara con el texto de cada destino. Coseno cercano a 1 = muy parecidos.
2. **K-Means**: agrupa los destinos por costo, clima y estilo. El número de grupos (*k*) se elige entre 4 y 9 con el **coeficiente silhouette** (mide qué tan bien separados quedan los grupos). Se calcula qué tan afín es el viajero a cada grupo.
3. **Filtros**: presupuesto (RN-01: `costo_diario × días ≤ presupuesto`) y zona geográfica.
4. **Puntaje final** combinando similitud y afinidad, más una **justificación** en lenguaje natural ("coincide con tu gusto por playa…").

### 6.3 Ranking de hoteles (`hotel_ranker.py`)

Puntaje de 0 a 100:
- **60%** puntaje ponderado de aspectos: ubicación 30%, calidad-precio 30%, servicio 25%, limpieza 15%.
- **30%** sentimiento de las reseñas: modelo TF-IDF + Regresión Logística (70%) combinado con un léxico de palabras positivas/negativas que entiende negaciones (30%).
- **10%** relevancia entre lo que pide el usuario y las etiquetas/reseñas del hotel ("piscina", "romántico").
- Filtro estricto: `precio_noche × noches ≤ presupuesto`.

### 6.4 Cómo se mide la calidad (`metrics.json`)

- **Accuracy**: % de aciertos.
- **F1 macro**: equilibrio entre precisión y recall en todas las clases.
- **Validación cruzada (CV5)**: se entrena y prueba 5 veces con partes distintas.
- **Set manual**: frases escritas a mano que no vienen de las plantillas (la prueba más honesta).
- **Silhouette**: calidad de los grupos de K-Means (de −1 a 1; mayor es mejor).

> Ojo para la sustentación: los resultados de 100% en intenciones se deben a que el corpus es sintético. El set manual y las pruebas con frases reales son la mejor evidencia.

---

## 7. La API (endpoints principales)

| Método | Ruta | Para qué |
|---|---|---|
| GET | `/api/health` | Estado del backend y de los modelos, número de destinos y hoteles. |
| POST | `/api/chat` | Enviar un mensaje y recibir respuesta + tarjetas. |
| GET | `/api/destinos` | Listar destinos con filtros (presupuesto, estilo, región…). |
| GET | `/api/hoteles` | Listar hoteles con filtros (destino, precio, estilo). |
| GET | `/api/hoteles/{id}` | Ficha de un hotel. |
| GET | `/api/presupuesto` | ¿Cuánto cuesta ir N días a un destino? (desglose). |
| POST / GET | `/api/reservas` | Crear y listar reservas. |
| PUT | `/api/reservas/{id}/agenda` | Agendar fechas, horas y huéspedes. |
| PUT | `/api/reservas/{id}/checklist` | Actualizar la lista de cosas para el viaje. |
| DELETE | `/api/reservas/{id}` | Cancelar una reserva. |
| GET | `/api/notificaciones` | Avisos de la campanita. |
| GET / PUT / DELETE | `/api/chats…` | Historial de chats. |
| GET / POST / DELETE | `/api/favoritos…` | Destinos guardados. |
| GET / PUT | `/api/perfil` | Nombre y preferencias de viaje. |
| GET | `/api/sync` | Todo el estado del usuario en una sola llamada. |

Cada petición puede traer la cabecera `X-User-Id` para separar los datos de cada usuario.

---

## 8. Cómo se guardan los datos del usuario

- **En el servidor**: SQLite (`data/app/viajaia.db`), que es la fuente de verdad.
- **En el navegador**: una copia en LocalStorage para que la app abra rápido y funcione sin conexión.
- **Cola de cambios (outbox)**: si el backend está apagado, cada cambio queda en una cola y se envía solo cuando vuelve la conexión.
- **Preferencias del perfil**: se guardan 600 ms después del último clic y el servidor las usa en **todos** los chats. Lo que la persona dice en el chat tiene prioridad sobre el perfil.

---

## 9. Decisiones importantes (para defender el proyecto)

| Decisión | Por qué |
|---|---|
| NLP sin spaCy (scikit-learn + regex + gazetteer) | Más liviano, explicable y suficiente para un dominio cerrado (turismo en Colombia). |
| Datos sintéticos con semilla fija | No hay un dataset público con precios en COP y reseñas por aspecto; la semilla hace que sea reproducible. |
| SQLite + outbox | Cero instalación, un archivo, y la app sigue funcionando offline. |
| Modelos cargados una sola vez al iniciar | Respuestas rápidas; no se reentrena en cada petición. |
| Voz en el navegador | Privacidad (el audio no sale del equipo) y cero costo de servidor. |
| Catálogo nuevo al final de la lista | Los `id` de destinos y hoteles no cambian, así las reservas guardadas siguen funcionando. |

---

## 10. Glosario

- **API REST**: forma de comunicar programas por HTTP usando rutas (`/api/chat`) y JSON.
- **Endpoint**: una ruta concreta de la API.
- **JSON**: formato de texto para intercambiar datos (`{"presupuesto_cop": 2000000}`).
- **CORS**: permiso para que la página (puerto 5173) hable con la API (puerto 8000).
- **Esquema (Pydantic)**: la forma que deben tener los datos; si no la cumplen, error 422.
- **Intención**: lo que el usuario quiere hacer (A, B o C).
- **Entidad**: un dato concreto dentro del mensaje (presupuesto, días, destino…).
- **TF-IDF**: convierte texto en números dando más peso a las palabras raras e importantes.
- **Similitud coseno**: mide qué tan parecidos son dos textos convertidos en vectores.
- **Regresión Logística**: modelo que clasifica y da la probabilidad de cada clase.
- **K-Means**: agrupa elementos parecidos en *k* grupos.
- **Silhouette**: mide si los grupos de K-Means quedaron bien separados.
- **Análisis de sentimiento**: decidir si una reseña es positiva o negativa.
- **Corpus**: conjunto de textos para entrenar.
- **Gazetteer**: diccionario de nombres de lugares.
- **Componente (React)**: pieza reutilizable de la interfaz.
- **Estado / Store**: datos que la interfaz recuerda (chats, reservas, perfil).
- **Offline first**: la app funciona primero con lo local y sincroniza después.
- **Outbox**: cola de cambios pendientes por enviar al servidor.
- **Tailwind**: CSS hecho con clases pequeñas que se combinan en el HTML.

---

## 11. Preguntas de repaso

1. ¿Qué tres intenciones reconoce ViajaIA y en qué se diferencian?
2. ¿Cómo se extrae "un millón y medio" como 1.500.000 COP?
3. ¿Por qué antes "Tengo 2 millones para 4 días en Medellín" mostraba Cartagena y cómo se solucionó?
4. ¿Qué hace `difflib` en el proyecto y por qué ayuda con la voz?
5. ¿Qué es la regla RN-01 y en qué partes del código se aplica?
6. ¿Para qué se usa K-Means en el recomendador y cómo se elige *k*?
7. ¿Cómo se calcula el puntaje de un hotel? ¿Qué peso tiene el sentimiento?
8. ¿Dónde se guardan las preferencias del usuario y cómo llegan al chat?
9. ¿Qué pasa si el backend está apagado y el usuario hace una reserva?
10. ¿Por qué los destinos y hoteles nuevos se agregan al final de los datos?
11. ¿Qué hace `iniciar.bat` la primera vez que se ejecuta?
12. ¿Qué prueban los archivos de `tests/` y cómo se corren?

---

*Guía creada el 3 de diciembre de 2026. Si el proyecto cambia, actualiza también esta guía.*
