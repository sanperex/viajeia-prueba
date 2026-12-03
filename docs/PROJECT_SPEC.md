# PROJECT_SPEC.md — ViajaIA: Asistente Inteligente de Turismo Multimodal

> **Etapa SDD:** 2. Especificación  
> **Propósito:** definir qué construir, para quién, con qué requisitos y cómo comprobarlo.

| Campo | Valor |
|---|---|
| Proyecto | ViajaIA (Asistente Conversacional Multimodal basado en Machine Learning para la Recomendación Personalizada de Destinos y Experiencias Turísticas) |
| Versión | 1.0 |
| Responsable | Emanuel Ocampo Tobón y Santiago Pérez Calle |
| Fecha | 2026-11-30 |
| Estado | Borrador |

## 1. Descripción general

Aplicación web conversacional con soporte multimodal (texto y voz) que actúa como asesor turístico personalizado. Resuelve el problema de abrumamiento y rigidez que enfrentan los viajeros al revisar múltiples portales con filtros estáticos y reseñas sesgadas, integrando modelos de Procesamiento de Lenguaje Natural (NLP), Clustering y Sistemas de Recomendación Híbridos para interpretar preferencias en lenguaje natural, sugerir destinos acordes al presupuesto y rankear los mejores hoteles y experiencias.

## 2. Objetivos

### Objetivo general

Desarrollar una aplicación web conversacional multimodal basada en Machine Learning capaz de interpretar las preferencias y restricciones presupuestales de un viajero en lenguaje natural (texto o voz) para recomendar de manera personalizada y justificada destinos turísticos, actividades y hoteles.

### Objetivos específicos

1. Implementar un módulo de Comprensión de Lenguaje Natural (NLP) en español que clasifique la intención del usuario (exploración, búsqueda específica o plan cerrado) y extraiga entidades clave (destino, presupuesto, días, acompañantes y estilo).
2. Construir un Sistema de Recomendación Híbrido (similitud coseno + clustering) junto con un Motor de Ranking de Hoteles basado en análisis de sentimiento y scoring ponderado que respete estrictamente el presupuesto indicado.
3. Desarrollar una interfaz web conversacional fluida estilo chat con entrada/salida por voz y renderizado de tarjetas visuales interactivas con la justificación de cada recomendación.

## 3. Usuarios y necesidades

- **Usuarios:** Viajeros, turistas y planificadores de viajes (individuales, parejas, familias o grupos de amigos) que buscan organizar escapadas o vacaciones ajustadas a sus gustos y presupuesto.
- **Problema:** Planificar un viaje requiere consultar decenas de plataformas con filtros rígidos y reseñas poco estructuradas, dificultando encontrar opciones reales tanto para quienes aún no saben adónde ir como para quienes ya tienen destino y buscan asegurar el mejor hospedaje y actividades dentro de su presupuesto.
- **Beneficio esperado:** Reducir el tiempo y la complejidad de planificación mediante una conversación natural (escrita o hablada) que entrega opciones filtradas por presupuesto, respaldadas por métricas reales de reseñas y acompañadas de una explicación clara de por qué se recomienda cada opción.

## 4. Alcance

### Incluye

- Interfaz web conversacional estilo chat con historial lateral de sesiones y chips de sugerencias rápidas.
- Entrada multimodal por texto y voz (Speech-to-Text mediante Web Speech API / Whisper) y salida opcional por voz (Text-to-Speech).
- Clasificación automática de intención del usuario (Intención A: Exploración, Intención B: Búsqueda específica, Intención C: Plan cerrado/Hospedaje) y extracción de entidades (NER).
- Formulación de 1 o 2 preguntas aclaratorias cortas cuando falte información crítica del viaje (como presupuesto o duración).
- Recomendación híbrida de destinos y ranking Top 5 de hoteles/lugares con tarjetas visuales enriquecidas (foto, presupuesto estimado, puntuación ML, etiquetas y justificación).
- Cuatro modos de conversación con chips: "tengo presupuesto, ¿a dónde voy?", "¿cuánto necesito para un destino?" (desglose de hospedaje, comida, transporte y actividades), "por mis gustos" y "hoteles por ciudad o región".
- Reserva **simulada** de hoteles (sin pago), campanita de notificaciones, agenda de fechas/horarios con confirmación y checklist de viaje.
- Vista de usuario "Mis viajes": viajes reservados/agendados, favoritos, preferencias (que la IA usa como contexto) y retomar el chat de cada viaje.
- Historial de chats en servidor (SQLite) con borrado individual o total, y respaldo local si el backend no responde.

### No incluye

- Pasarela de pagos ni reservas reales con los hoteles (las reservas son de demostración), ni emisión de tiquetes aéreos o vouchers hoteleros.
- Conexión en vivo a APIs comerciales de tarifas dinámicas de aerolíneas o cadenas hoteleras (se opera sobre datasets curados y procesados).
- Creación de cuentas de usuario con autenticación bancaria o almacenamiento de documentos de identidad y grabaciones de audio sin procesar.

## 5. Requisitos funcionales

### RF-01 — Comprensión de intención y extracción de entidades (NLP)

- **Descripción:** El sistema debe analizar cada mensaje en español del usuario para clasificarlo en una de tres intenciones (A: Exploración, B: Búsqueda específica, C: Plan cerrado/Hospedaje) y extraer entidades relevantes (ciudad/región, presupuesto, días de viaje, acompañantes y estilo).
- **Entrada:** Cadena de texto enviada por el usuario (escrita o transcrita desde voz).
- **Salida:** Objeto estructurado con la intención detectada y el diccionario de variables extraídas.

### RF-02 — Diálogo aclaratorio por información incompleta

- **Descripción:** Cuando el sistema detecte que faltan variables esenciales para generar una recomendación precisa (por ejemplo, presupuesto o número de días), debe formular 1 o 2 preguntas cortas antes de emitir sugerencias.
- **Entrada:** Mensaje inicial incompleto o ambiguo del usuario.
- **Salida:** Respuesta conversacional breve solicitando únicamente los datos faltantes.

### RF-03 — Recomendación híbrida de destinos y ranking Top 5 de hoteles

- **Descripción:** Con el perfil del viajero completo, el sistema debe calcular la afinidad mediante similitud coseno y clustering sobre el dataset de destinos (para exploración/búsqueda) o evaluar reseñas reales mediante análisis de sentimiento y scoring ponderado (para hospedaje/lugares), devolviendo opciones estrictamente dentro del presupuesto.
- **Entrada:** Perfil estructurado del usuario (gustos, destino opcional, presupuesto máximo, días y acompañantes).
- **Salida:** Lista rankeada (hasta Top 5) con puntuación del modelo ML, costo estimado, etiquetas clave y justificación textual de cada recomendación.

### RF-04 — Interacción multimodal (voz y texto) y tarjetas enriquecidas

- **Descripción:** La interfaz web debe permitir al usuario enviar mensajes por texto, activar el micrófono para dictar por voz (mostrando onda de audio), activar lectura en voz alta (modo manos libres) y visualizar las recomendaciones en tarjetas interactivas dentro del chat.
- **Entrada:** Clic en micrófono, selección de chip rápido o envío de texto en la barra de chat.
- **Salida:** Transcripción en pantalla, respuesta textual/hablada del asistente y renderizado de tarjetas visuales de destinos u hoteles.

## 6. Requisitos no funcionales

- **RNF-01 (Rendimiento):** El tiempo de respuesta de inferencia de los modelos serializados desde el backend hasta el renderizado de tarjetas en el navegador debe ser inferior a 3 segundos en ejecución local estándar.
- **RNF-02 (Seguridad):** No se deben almacenar grabaciones de audio crudas ni datos personales identificables; las credenciales de APIs externas deben gestionarse mediante variables de entorno (`.env`) y las entradas deben validarse con Pydantic.
- **RNF-03 (Usabilidad):** La interfaz debe seguir un diseño limpio estilo chat conversacional con chips de sugerencias rápidas que permitan probar el sistema con un solo clic y retroalimentación visual clara durante la captura de voz.
- **RNF-04 (Mantenibilidad):** El código debe estar desacoplado en módulos independientes (`frontend`, `backend`, `ml_core`, `data`, `models`) con modelos previamente entrenados y serializados para evitar reentrenamientos en tiempo de ejecución.
- **RNF-05 (Compatibilidad):** La aplicación web debe funcionar correctamente en navegadores modernos basados en Chromium/WebKit con soporte estándar para Web Speech API.

## 7. Tecnologías

| Tecnología | Función | Obligatoria |
|---|---|---|
| Python | Lenguaje principal en el backend para procesamiento de datos, entrenamiento y ejecución de modelos ML. | Sí |
| JavaScript (ES6+) / JSX | Lenguaje del frontend para la lógica conversacional, estado del chat y captura/síntesis de audio. | Sí |
| React + Vite + Tailwind CSS | Framework y herramientas de interfaz web para construir el chat fluido, ondas de audio y tarjetas visuales. | Sí |
| FastAPI | Framework backend para exponer los modelos de ML mediante endpoints REST asíncronos. | Sí |
| scikit-learn, pandas, numpy | Bibliotecas de ML y análisis de datos para TF-IDF, similitud coseno, clustering y scoring ponderado. | Sí |
| spaCy / Transformers (BERT/DistilBERT) | Opcional desde v1.1: el NLP usa scikit-learn (TF-IDF + Regresión Logística) y NER por gazetteer + regex. | No |
| Web Speech API / Whisper | Herramientas multimodales para transcripción de voz a texto (STT) y síntesis de voz (TTS). | Sí |

## 8. Arquitectura propuesta

- **Estilo arquitectónico:** Arquitectura Cliente-Servidor desacoplada basada en API REST, con separación entre entrenamiento offline (notebooks) e inferencia online mediante modelos serializados.
- **Motivo:** Permite ejecutar inferencias rápidas de Machine Learning en Python sin bloquear la interfaz de usuario en React, facilita actualizar los modelos o datasets sin alterar el frontend y mantiene limpia la separación de responsabilidades.
- **Componentes principales:** Frontend Conversacional (React + Vite + Tailwind CSS), API Backend (FastAPI + Pydantic), Núcleo de Machine Learning (`nlp_engine`, `recommender`, `hotel_ranker`, `speech_service`) y Capa de Datos/Modelos Serializados (`data/processed/`, `models/`).

> La arquitectura técnica detallada se desarrolla en `PLAN.md`.

## 9. Estructura inicial de carpetas

```text
viaja-ia/
├── CONSTITUTION.md
├── PROJECT_SPEC.md
├── PLAN.md
├── TASKS.md
├── README.md
├── requirements.txt
├── data/
│   ├── raw/
│   └── processed/
├── models/
├── notebooks/
└── src/
    ├── backend/
    ├── ml_core/
    └── frontend/
```

## 10. Módulos

### Módulo 1 — Comprensión de Lenguaje Natural (`nlp_engine.py`)

- **Responsabilidad:** Analizar el texto del usuario para identificar su intención de viaje y extraer parámetros estructurados.
- **Funciones:** `classify_intent()`, `extract_entities()`, `check_missing_info()`.
- **Requisitos relacionados:** RF-01, RF-02

### Módulo 2 — Sistema de Recomendación Híbrido (`recommender.py`)

- **Responsabilidad:** Calcular similitud con los gustos del usuario, segmentar por perfil de viajero y filtrar destinos estricto por presupuesto.
- **Funciones:** `vectorize_preferences()`, `compute_cosine_similarity()`, `filter_by_budget()`, `generate_destination_justification()`.
- **Requisitos relacionados:** RF-03

### Módulo 3 — Motor de Ranking de Hoteles y Lugares (`hotel_ranker.py`)

- **Responsabilidad:** Evaluar reseñas reales mediante análisis de sentimiento y scoring ponderado (servicio, ubicación, limpieza y calidad-precio) para generar el Top 5.
- **Funciones:** `analyze_review_sentiment()`, `calculate_weighted_score()`, `rank_top_hotels()`.
- **Requisitos relacionados:** RF-03

### Módulo 4 — Interfaz Multimodal y Servicio de Voz (`frontend/` y `speech_service.py`)

- **Responsabilidad:** Gestionar el flujo de chat, entrada/salida de voz y visualización de tarjetas interactivas de recomendación.
- **Funciones:** `handleVoiceCapture()`, `speakResponse()`, `renderRecommendationCards()`, `sendChatMessage()`.
- **Requisitos relacionados:** RF-04

## 11. Entidades y datos principales

| Entidad o dato | Atributo | Tipo | Propósito |
|---|---|---|---|
| ConsultaUsuario | `mensaje`, `intencion`, `presupuesto`, `dias`, `destino`, `estilo`, `acompanantes` | `str`, `float`, `int`, `list[str]` | Representar la entrada del viajero y las variables extraídas durante la sesión conversacional. |
| DestinoTuristico | `id`, `nombre`, `region`, `costo_diario`, `clima`, `etiquetas_estilo`, `descripcion`, `imagen_url` | `int`, `str`, `float`, `list[str]` | Almacenar la información estructurada de cada destino para similitud coseno, clustering y filtrado presupuestal. |
| HotelLugar | `id`, `nombre`, `destino`, `precio_noche`, `puntaje_servicio`, `puntaje_ubicacion`, `puntaje_limpieza`, `puntaje_calidad_precio` | `int`, `str`, `float` | Permitir el cálculo del scoring ponderado a partir de reseñas históricas para construir el Top 5. |
| TarjetaRecomendacion | `titulo`, `costo_estimado`, `puntuacion_ml`, `etiquetas`, `justificacion`, `imagen_url` | `str`, `float`, `list[str]` | Estructurar cada recomendación devuelta por la API para su renderizado visual en el chat. |

## 12. Gestión de estado

- **Estados que cambian:** Historial de conversaciones activas, contexto acumulado de entidades del viaje actual (presupuesto, días, destino, preferencias), estado de grabación de audio (inactivo/grabando/procesando) y estado del modo manos libres (TTS activado/desactivado).
- **Cómo se administrarán:** En el frontend mediante hooks de estado de React (`useState`/`useEffect`) respaldados por `LocalStorage` para conservar el historial de chats en el navegador, y envío del contexto acumulado en cada petición JSON hacia FastAPI.
- **Si no aplica:** N/A (aplica gestión de estado conversacional en sesión).

## 13. Interfaz de usuario

- **Tipo:** Web (Aplicación de página única - SPA responsiva estilo Chat IA).
- **Pantalla o vista 1:** Vista principal de conversación con panel lateral izquierdo para historial de chats, área central de mensajes con tarjetas visuales enriquecidas (foto, costo, puntuación ML, etiquetas y justificación) y barra inferior con campo de texto, botón de micrófono y chips de sugerencias rápidas.
- **Pantalla o vista 2:** Estado activo de interacción multimodal con animación de onda de audio en tiempo real durante el dictado por voz, texto transcrito editable antes de enviar y control de audio para respuesta hablada.
- **Accesibilidad básica:** Contraste adecuado en texto y tarjetas, etiquetas descriptivas (`aria-label`) en controles de micrófono/envío, soporte de envío mediante tecla `Enter` y retroalimentación textual simultánea a la salida de voz.

## 14. Navegación y flujo

1. El usuario abre la aplicación web, visualiza el saludo inicial con chips de sugerencias rápidas e ingresa su solicitud por texto o voz.
2. El frontend envía el mensaje al backend FastAPI donde se valida el formato y se ejecuta el análisis NLP (clasificación de intención y extracción de entidades).
3. Si faltan datos clave (presupuesto o días), el asistente responde con 1 o 2 preguntas cortas; si el perfil está completo, ejecuta el recomendador híbrido o el ranker de hoteles respetando el presupuesto.
4. El frontend recibe la respuesta estructurada, muestra el mensaje conversacional junto con las tarjetas interactivas y reproduce el audio si el modo manos libres está activo.
5. Al tocar un hotel se abre su detalle; "Reservar este hotel" crea la reserva (`POST /api/reservas`) y el botón cambia a "Tu reservación ha sido reservada".
6. Desde la campanita el usuario agenda check-in/check-out, horarios y huéspedes (`PUT /api/reservas/{id}/agenda`); una ventana confirma el resumen y el viaje queda en "Mis viajes".

## 15. Persistencia de datos

- **Datos que deben guardarse:** Datasets procesados de destinos turísticos y reseñas de hoteles, artefactos entrenados de los modelos de ML (`.joblib`/`.pkl`), chats, reservas, agenda, checklist, favoritos y preferencias del viajero.
- **Ubicación:** `data/processed/` y `models/` en el servidor; datos del viajero en SQLite (`data/app/viajaia.db`, configurable con `VIAJAIA_DB_PATH`), separados por usuario (cabecera `X-User-Id`). El navegador guarda una copia en `LocalStorage` y una cola de cambios pendientes si el backend está apagado.
- **Duración:** Permanente para datasets, modelos y base SQLite hasta que el usuario borre sus chats o cancele sus reservas.
- **Protección:** No se almacenan audios crudos ni datos personales sensibles; las claves de entorno (`.env`) quedan excluidas del control de versiones mediante `.gitignore`.

## 16. Reglas de negocio

- **RN-01:** Ningún destino, actividad u hotel recomendado puede superar el presupuesto máximo indicado por el usuario para la duración total del viaje.
- **RN-02:** Cuando la consulta del usuario carezca de presupuesto o duración del viaje, el asistente debe realizar máximo 1 o 2 preguntas aclaratorias antes de presentar recomendaciones.
- **RN-03:** Toda tarjeta de recomendación debe incluir explícitamente su puntuación calculada por el modelo de Machine Learning y una justificación comprensible basada en los gustos o métricas de reseñas del usuario.

## 17. Restricciones negativas

El sistema **NO** debe:

- Recomendar opciones que excedan el rango presupuestal definido por el usuario.
- Ejecutar procesos pesados de entrenamiento de modelos dentro de las peticiones HTTP en tiempo real.
- Depender exclusivamente de filtros estáticos rígidos ignorando el módulo de Procesamiento de Lenguaje Natural y los modelos propios de ML.
- Almacenar grabaciones de audio sin procesar o solicitar datos personales sensibles innecesarios.

## 18. Manejo de errores

| Situación | Comportamiento esperado |
|---|---|
| Mensaje vacío o caracteres inválidos enviados al chat | Validar en frontend y backend (Pydantic) y mostrar un aviso solicitando ingresar una consulta válida. |
| Presupuesto demasiado bajo sin coincidencias en el dataset | Informar amablemente al usuario que no hay opciones dentro de ese monto exacto y sugerir el presupuesto mínimo disponible en el catálogo. |
| Error de micrófono, permiso denegado o silencio en captura de voz | Capturar la excepción de Web Speech API y mostrar un mensaje claro invitando a revisar permisos o escribir la consulta por texto. |
| Error interno en inferencia del backend | Capturar la excepción en FastAPI y devolver una respuesta controlada en español sin exponer trazas técnicas del servidor. |

## 19. Criterios de aceptación

- **CA-01:** Dado un mensaje en español (por texto o voz), el sistema clasifica correctamente su intención (A, B o C) y extrae el presupuesto y preferencias clave.
- **CA-02:** Ante una consulta incompleta (ej. *"Quiero viajar a un lugar frío"* sin presupuesto ni días), el sistema responde con 1 o 2 preguntas cortas antes de mostrar tarjetas.
- **CA-03:** Todas las tarjetas de destinos u hoteles mostradas en el chat tienen un costo estimado menor o igual al presupuesto del usuario e incluyen puntuación ML, etiquetas y justificación.

## 20. Casos de prueba

| ID | Requisito | Escenario | Resultado esperado |
|---|---|---|---|
| CP-01 | RF-01, RF-03 | Usuario ingresa *"Tengo $800.000 COP para un fin de semana de descanso en la naturaleza"*. | Clasifica Intención A, extrae presupuesto `$800.000 COP` y estilo `naturaleza`, y muestra tarjetas de destinos dentro de ese presupuesto. |
| CP-02 | RF-01, RF-03 | Usuario ingresa *"Ya voy a Cartagena, recomiéndame los mejores hoteles"* con presupuesto definido. | Clasifica Intención C, ejecuta el ranker de reseñas y devuelve el Top 5 de hoteles en Cartagena con justificación de calidad-precio y ubicación. |
| CP-03 | RF-02 | Usuario escribe *"Quiero ir a la playa"* sin indicar presupuesto ni días. | El asistente formula 1 o 2 preguntas breves solicitando presupuesto aproximado y días de viaje sin mostrar tarjetas aún. |
| CP-04 | RF-04 | Usuario pulsa el botón del micrófono y dicta una consulta de viaje. | Se visualiza la onda de audio, se transcribe correctamente la voz a texto y se procesa la recomendación en el chat. |

## 21. Instrucciones para la IA

1. Leer `CONSTITUTION.md` y este documento.
2. Respetar el alcance y las tecnologías autorizadas.
3. No inventar funcionalidades ni dependencias.
4. Preguntar ante contradicciones.
5. Desarrollar tareas de `TASKS.md` una por una.
6. Explicar cambios y relacionarlos con requisitos.
7. Reportar pruebas ejecutadas y pendientes por separado.

## 22. Orden recomendado de implementación

1. **Preparación:** Definir el alcance geográfico del dataset, recolectar/limpiar datos base de destinos y reseñas de hoteles, y configurar el repositorio y entornos virtuales.
2. **Módulo principal:** Entrenar, evaluar y serializar el motor de NLP (clasificación de intenciones y NER), el recomendador híbrido (similitud coseno + clustering) y el ranker de hoteles (sentimiento + scoring ponderado).
3. **Interfaz e integración:** Implementar los endpoints REST en FastAPI, construir la interfaz conversacional en React + Tailwind CSS con soporte multimodal de voz y conectar el flujo completo de extremo a extremo.
4. **Pruebas:** Ejecutar pruebas unitarias, de integración y funcionales verificando las 3 intenciones, el flujo aclaratorio y el cumplimiento estricto del presupuesto.
5. **Documentación:** Redactar `README.md`, documentar instalación, ejecución, endpoints y registrar resultados y limitaciones conocidas.

## 23. Resultado esperado

Al finalizar el proyecto, **ViajaIA** funcionará como una aplicación web conversacional multimodal (entrada y salida por texto y voz) que actúa como asesor turístico personalizado. El sistema comprenderá lenguaje natural en español para clasificar la intención del usuario, extraer variables clave del viaje, realizar preguntas aclaratorias cuando falten datos y devolver recomendaciones personalizadas mediante tarjetas visuales interactivas con fotografía, presupuesto estimado estricto dentro del límite del usuario, puntuación de Machine Learning, etiquetas descriptivas y justificación textual.

## 24. Definición de terminado

- [x] Requisitos obligatorios implementados.
- [x] Restricciones respetadas.
- [x] Criterios de aceptación verificados.
- [x] Casos de prueba documentados.
- [x] Errores y limitaciones conocidos registrados.
- [x] Código y documentación disponibles.

## 25. Registro de cambios

| Versión | Fecha | Modificación | Responsable |
|---|---|---|---|
| 1.0 | 2026-11-30 | Especificación inicial | Emanuel Ocampo Tobón y Santiago Pérez Calle |
| 1.1 | 2026-12-01 | Implementación completa: datasets de Colombia en COP, modelos ML reales, API FastAPI, interfaz premium y 93 pruebas automáticas. NLP sin spaCy. | Santiago Pérez Calle |
| 1.2 | 2026-12-03 | Diseño blanco + pastel, 4 modos de chat, reservas simuladas con campanita y agenda, vista "Mis viajes", persistencia SQLite con endpoints de reservas, chats, favoritos y perfil. 116 pruebas. | Santiago Pérez Calle |
