# PLAN.md — ViajaIA: Asistente Inteligente de Turismo Multimodal

> **Etapa SDD:** 4. Planificación  
> **Propósito:** explicar cómo se implementarán los requisitos aprobados.

| Campo | Valor |
|---|---|
| Proyecto | ViajaIA (Asistente Conversacional Multimodal basado en Machine Learning para la Recomendación Personalizada de Destinos y Experiencias Turísticas) |
| Versión | 1.0 |
| Responsable | Emanuel Ocampo Tobón y Santiago Pérez Calle |
| Fecha | 2026-11-30 |
| Estado | Borrador |

## 1. Objetivo del plan

Desarrollar una aplicación web cliente-servidor con interfaz conversacional multimodal (texto y voz) respaldada por una API REST asíncrona en FastAPI y un núcleo de Machine Learning en Python. Se construirá un sistema modular capaz de entrenar y serializar modelos de Procesamiento de Lenguaje Natural (clasificación de intenciones y extracción NER), un recomendador híbrido de destinos (similitud coseno, clustering y filtro estricto de presupuesto) y un motor de ranking de hoteles/lugares basado en análisis de sentimiento y scoring ponderado, entregando resultados en tarjetas visuales interactivas.

## 2. Documentos de referencia

- `CONSTITUTION.md` — versión 1.0
- `PROJECT_SPEC.md` — versión 1.0
- Decisiones aprobadas en la clarificación: alcance geográfico acotado a turismo en Colombia y destinos principales, separación entre entrenamiento offline en notebooks e inferencia online con modelos serializados, y uso de Web Speech API en navegador como mecanismo principal de entrada/salida por voz.

## 3. Tecnologías y dependencias

| Tecnología | Uso | Versión acordada |
|---|---|---|
| Python | Lenguaje principal para backend, procesamiento de datasets y entrenamiento/ejecución de modelos ML. | 3.11+ |
| JavaScript (ES6+) / JSX | Lenguaje del frontend para la interfaz tipo chat, gestión de estados y control de voz. | ES2023 |
| React + Vite + Tailwind CSS | Framework y estilos para construir la interfaz conversacional, ondas de audio y tarjetas dinámicas. | React 18+ / Vite 5+ |
| FastAPI + Uvicorn | Framework backend para exponer los modelos de ML mediante API REST asíncrona. | Última estable |
| scikit-learn, pandas, numpy | Bibliotecas de ciencia de datos y ML para TF-IDF, similitud coseno, clustering y scoring ponderado. | Última estable |
| spaCy / Transformers (BERT/DistilBERT) | Opcional (v1.1): no se usa; el NLP corre con scikit-learn + regex. | — |
| Web Speech API / Whisper | Herramientas multimodales para transcripción de voz (STT) y síntesis de voz (TTS). | Nativa / Última estable |

- **Dependencias adicionales:** `joblib` (serialización de modelos `.pkl`/`.joblib`), `pydantic` (validación estricta de esquemas de entrada/salida en FastAPI), `python-multipart` (manejo opcional de archivos de audio para Whisper) y `lucide-react` (iconografía limpia de interfaz).
- **Justificación:** Python con `scikit-learn`, `pandas` y `spaCy`/`Transformers` permite construir modelos ligeros, explicables y reproducibles en notebooks antes de servirlos en FastAPI con baja latencia; React con Vite y Tailwind CSS agiliza la creación de una interfaz tipo chat responsiva con soporte nativo para Web Speech API.

## 4. Arquitectura técnica

- **Arquitectura:** Arquitectura Cliente-Servidor desacoplada basada en API REST, con separación estricta entre entrenamiento offline (notebooks) e inferencia online mediante modelos serializados cargados en memoria.
- **Justificación:** Evita ejecutar entrenamientos costosos durante las peticiones de usuario, mantiene la lógica de Machine Learning aislada de la interfaz gráfica y permite actualizar datasets o modelos sin modificar el frontend.
- **Componentes:** Frontend Conversacional (React + Vite + Tailwind CSS), Servidor API Backend (FastAPI + Pydantic), Núcleo de Machine Learning (`nlp_engine`, `recommender`, `hotel_ranker`, `speech_service`) y Almacenamiento de Datos/Artefactos (`data/processed/`, `models/`).
- **Comunicación entre componentes:** El Frontend envía peticiones HTTP POST en formato JSON (incluyendo mensaje actual, contexto de entidades acumuladas y preferencias) hacia los endpoints de FastAPI; el Backend coordina las llamadas internas a los módulos de Python y responde con un objeto JSON estructurado que contiene el texto conversacional y el arreglo de tarjetas de recomendación.

## 5. Estructura de carpetas

```text
viaja-ia/
├── docs/
│   ├── CONSTITUTION.md
│   ├── PROJECT_SPEC.md
│   ├── PLAN.md
│   └── TASKS.md
├── data/
│   ├── raw/
│   └── processed/
├── models/
├── notebooks/
│   └── entrenamiento_modelos.ipynb
├── src/
│   ├── backend/
│   │   ├── api/
│   │   ├── schemas/
│   │   └── main.py
│   ├── ml_core/
│   │   ├── nlp_engine.py
│   │   ├── recommender.py
│   │   ├── hotel_ranker.py
│   │   └── speech_service.py
│   └── frontend/
│       ├── src/
│       │   ├── components/
│       │   ├── services/
│       │   └── App.jsx
│       └── package.json
├── tests/
├── README.md
└── requirements.txt
```

Se agrupan los documentos SDD dentro de `docs/` para mantener limpia la raíz del repositorio y se incorporan `data/`, `models/` y `notebooks/` respecto a la vista inicial de `PROJECT_SPEC.md` para separar explícitamente los datasets curados, los modelos entrenados serializados y los cuadernos de experimentación.

## 6. Módulos y responsabilidades

### Módulo 1 — Comprensión de Lenguaje Natural (`nlp_engine.py`)

- **Responsabilidad:** Analizar el mensaje en español del usuario para identificar su intención de viaje y extraer variables clave.
- **Entradas:** Texto del usuario (escrito o transcrito desde voz) y diccionario de contexto acumulado de la sesión.
- **Procesamiento:** Limpieza de texto, clasificación mediante TF-IDF + Regresión Logística/SVM o DistilBERT (Intención A: Exploración, Intención B: Búsqueda específica, Intención C: Plan cerrado/Hospedaje), extracción NER con gazetteer del catálogo + expresiones regulares (destino, presupuesto, días, acompañantes, estilo) y verificación de datos faltantes.
- **Salidas:** Diccionario estructurado con la intención predicha, entidades extraídas y bandera/lista de variables faltantes para formular 1 o 2 preguntas aclaratorias.
- **Requisitos relacionados:** RF-01, RF-02

### Módulo 2 — Sistema de Recomendación Híbrido (`recommender.py`)

- **Responsabilidad:** Seleccionar y ordenar los destinos turísticos y actividades más afines al perfil del viajero dentro de su presupuesto.
- **Entradas:** Entidades extraídas del usuario (gustos/estilo, presupuesto máximo, días, acompañantes) y dataset procesado de destinos.
- **Procesamiento:** Vectorización de gustos mediante TF-IDF/embeddings, cálculo de similitud coseno contra el catálogo, agrupación por perfil de viajero mediante clustering (K-Means/DBSCAN) y filtrado estricto por presupuesto máximo.
- **Salidas:** Lista rankeada (Top 5) de destinos/experiencias con puntuación ML, costo estimado, etiquetas y justificación textual.
- **Requisitos relacionados:** RF-03

### Módulo 3 — Motor de Ranking de Hoteles y Lugares (`hotel_ranker.py`)

- **Responsabilidad:** Evaluar reseñas reales de hoteles y atracciones para recomendar el Top 5 personalizado en un destino específico.
- **Entradas:** Destino seleccionado, presupuesto disponible y dataset procesado de hoteles con reseñas históricas.
- **Procesamiento:** Análisis de sentimiento sobre reseñas evaluando calidad de servicio, ubicación, limpieza y relación calidad-precio, aplicando scoring ponderado y filtro presupuestal.
- **Salidas:** Top 5 de hoteles/lugares con puntuación ML, métricas destacadas y justificación personalizada de la recomendación.
- **Requisitos relacionados:** RF-03

### Módulo 4 — Interfaz Multimodal y Servicio de Voz (`frontend/` y `speech_service.py`)

- **Responsabilidad:** Proveer la interfaz web conversacional con soporte de texto/voz y renderizado de tarjetas interactivas.
- **Entradas:** Interacciones del usuario (texto, voz por micrófono, clics en chips rápidos) y respuestas JSON desde FastAPI.
- **Procesamiento:** Transcripción de voz a texto (Web Speech API / Whisper), gestión de estado de conversación en React, renderizado de tarjetas visuales enriquecidas y síntesis de voz opcional (Text-to-Speech).
- **Salidas:** Mensajes conversacionales en pantalla, ondas de audio activas, tarjetas interactivas y audio hablado en modo manos libres.
- **Requisitos relacionados:** RF-04

## 7. Flujo técnico

1. **Recepción de entrada:** El usuario escribe un mensaje, selecciona un chip sugerido o habla por el micrófono (transcrito a texto por Web Speech API / Whisper).
2. **Validación:** El frontend envía el payload al endpoint `/api/chat` de FastAPI, donde Pydantic valida que el mensaje no esté vacío y cumpla los tipos esperados.
3. **Procesamiento:** `nlp_engine.py` clasifica la intención (A, B o C) y extrae entidades; si faltan presupuesto o días, devuelve inmediatamente 1 o 2 preguntas cortas aclaratorias.
4. **Integración:** Con el perfil completo, el backend invoca `recommender.py` o `hotel_ranker.py`, que ejecutan similitud coseno, clustering, análisis de sentimiento y filtrado estricto de presupuesto.
5. **Presentación o almacenamiento:** FastAPI retorna la respuesta textual junto con los objetos de tarjetas en JSON; React actualiza el historial en `LocalStorage`, renderiza las tarjetas en el chat y reproduce la voz si el modo manos libres está activo.

## 8. Diseño de datos

| Dato | Tipo | Origen | Destino |
|---|---|---|---|
| Mensaje y contexto de sesión | JSON (`str`, `dict`, `list`) | Frontend React (Usuario) | Backend FastAPI / `nlp_engine.py` |
| Catálogo de destinos turísticos | CSV (`str`, `float`, `list[str]`) | Datasets abiertos (Kaggle) curados | `recommender.py` (`data/processed/destinos_colombia.csv`) |
| Catálogo y reseñas de hoteles | CSV (`str`, `float`, `int`) | Datasets abiertos (TripAdvisor/Booking) | `hotel_ranker.py` (`data/processed/hoteles_colombia.csv`) |
| Modelos entrenados serializados | Binario `.joblib` / `.pkl` | `notebooks/entrenamiento_modelos.ipynb` | Memoria de FastAPI al arrancar (`models/`) |

- **Persistencia:** Archivos estructurados CSV en `data/processed/` para los datos turísticos, archivos binarios `.joblib`/`.pkl` en `models/` para los artefactos ML y SQLite (`data/app/viajaia.db`) para chats, reservas, agenda, favoritos y perfil; el navegador mantiene una copia en `LocalStorage` y reenvía los cambios pendientes al reconectar.
- **Validaciones:** Esquemas Pydantic en FastAPI verifican que los montos de presupuesto sean numéricos positivos, la duración en días sea un entero válido y los campos de texto estén saneados antes de entrar al pipeline NLP.

## 9. Diseño de interfaz

- **Tipo:** Web (Aplicación de página única - SPA responsiva estilo Chat IA).
- **Pantallas:** Vista principal única de chat conversacional dividida en barra lateral izquierda (historial de conversaciones y botón de nuevo chat) y área central de conversación.
- **Controles principales:** Barra inferior de entrada de texto, botón de micrófono con animación de onda de audio al hablar, botón de activación de lectura por voz (modo manos libres), chips de sugerencias rápidas y tarjetas visuales interactivas de destino/hotel.
- **Interacciones:** El usuario inicia desde un chip rápido o su propia consulta por voz/texto; si hay ambigüedad responde 1 o 2 preguntas breves y visualiza dentro del hilo del chat las tarjetas con fotografía, presupuesto estimado, puntuación ML, etiquetas y justificación.

## 10. Fases de implementación

### Fase 1 — Preparación

- **Objetivo:** Configurar el entorno de desarrollo y construir los datasets limpios de destinos y reseñas de hoteles.
- **Actividades:** Crear estructura de carpetas y entorno virtual Python/Node; recopilar, limpiar y etiquetar 100 a 300 destinos turísticos y reseñas de hoteles en `data/processed/`.
- **Entregable:** Repositorio configurado con dependencias instaladas y archivos CSV procesados listos para entrenamiento.

### Fase 2 — Núcleo funcional

- **Objetivo:** Entrenar, evaluar y serializar los modelos de Machine Learning y construir la API REST en FastAPI.
- **Actividades:** Desarrollar en `notebooks/` el clasificador de intenciones, extractor NER, recomendador híbrido y ranker de hoteles; exportar artefactos a `models/` y programar los módulos en `src/ml_core/` y `src/backend/`.
- **Entregable:** Servidor FastAPI funcional exponiendo endpoints de inferencia con modelos entrenados reales.

### Fase 3 — Interfaz e integración

- **Objetivo:** Desarrollar la interfaz web conversacional multimodal y conectarla con el backend.
- **Actividades:** Construir la UI en React + Vite + Tailwind CSS con historial, chips rápidos y tarjetas enriquecidas; integrar Web Speech API / Whisper y TTS; conectar con `/api/chat` gestionando el flujo aclaratorio.
- **Entregable:** Aplicación web completa integrada de extremo a extremo (voz/texto → ML → tarjetas).

### Fase 4 — Validación y entrega

- **Objetivo:** Verificar el cumplimiento de requisitos, corregir errores y finalizar la documentación.
- **Actividades:** Ejecutar pruebas unitarias, de integración y funcionales sobre las 3 intenciones y límites de presupuesto; documentar defectos resueltos y redactar `README.md`.
- **Entregable:** Sistema validado, libre de errores críticos y listo para presentación.

## 11. Estrategia de pruebas

- **Unitarias:** Comprobar de forma aislada la precisión de clasificación de intenciones y extracción de presupuesto/días en `nlp_engine.py`, el filtrado estricto de presupuesto y similitud coseno en `recommender.py`, y el scoring ponderado en `hotel_ranker.py`.
- **Integración:** Verificar la comunicación HTTP entre React y FastAPI (`/api/chat`), validando la persistencia del contexto conversacional entre turnos y el mapeo de respuestas JSON hacia las tarjetas visuales.
- **Funcionales:** Ejecutar escenarios completos para Intención A (exploración), Intención B (búsqueda específica), Intención C (ranking Top 5 de hoteles), diálogo aclaratorio por falta de datos y entrada/salida por voz.
- **Errores:** Probar envío de mensajes vacíos, presupuestos por debajo del mínimo del catálogo, denegación de permisos de micrófono en el navegador y manejo de excepciones internas en FastAPI.

| Requisito | Prueba | Evidencia |
|---|---|---|
| RF-01 | Clasificación de mensajes en Intención A, B y C con extracción de presupuesto y días. | Registro de ejecución de pruebas unitarias y métricas en notebook. |
| RF-02 | Envío de consulta incompleta (*"Quiero ir a la playa"*) esperando 1-2 preguntas cortas. | Captura de pantalla del flujo conversacional antes de emitir tarjetas. |
| RF-03 | Consulta con presupuesto definido verificando que ninguna tarjeta exceda el monto y muestre puntuación ML. | Respuesta JSON de `/api/chat` y captura de tarjetas renderizadas. |
| RF-04 | Dictado de consulta mediante micrófono y reproducción de respuesta en modo manos libres. | Demostración funcional con onda de audio activa y texto transcrito. |

## 12. Seguridad y errores

- **Riesgos:** Exposición accidental de claves de API (ej. Whisper) en el repositorio, envío de payloads malformados o vacíos al backend y fallos de captura de audio por permisos del navegador.
- **Validaciones:** Validación estricta de esquemas de entrada mediante Pydantic en FastAPI (tipos de datos, longitud mínima de texto, rangos positivos de presupuesto), configuración de CORS restringido y manejo de secretos exclusivamente mediante archivo `.env` ignorado por Git.
- **Respuesta ante fallos:** FastAPI capturará excepciones mediante manejadores controlados devolviendo mensajes claros en español con códigos HTTP apropiados sin exponer trazas internas; React mostrará alertas amigables invitando a escribir si falla el micrófono o a ajustar el presupuesto si no hay coincidencias exactas.

## 13. Riesgos técnicos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Datasets turísticos incompletos o con precios heterogéneos | Alto | Acotar el alcance geográfico inicial a Colombia y destinos principales, normalizando manualmente rangos de costo diario y etiquetas en un catálogo base de 100-300 registros. |
| Imprecisión en extracción NER de montos o fallos de voz por ruido ambiental | Medio | Combinar reglas/expresiones regulares con el gazetteer de destinos para extraer cifras y días, implementar el flujo de 1-2 preguntas aclaratorias y permitir editar el texto transcrito antes de enviarlo. |

## 14. Control de versiones

- **Repositorio:** GitHub (`viaja-ia-turismo-multimodal`)
- **Rama principal:** `main`
- **Estrategia de integración:** Trabajo colaborativo entre Emanuel Ocampo Tobón y Santiago Pérez Calle utilizando `main` como rama estable, `develop` para integración continua y ramas `feature/<modulo>` por funcionalidad.
- **Reglas para commits y revisiones:** Seguir Conventional Commits (`feat:`, `fix:`, `ml:`, `docs:`, `refactor:`) con mensajes descriptivos en español e integrar cambios mediante Pull Requests revisados mutuamente verificando que la aplicación ejecute sin errores.

## 15. Criterios para iniciar la implementación

- [ ] Constitución aprobada.
- [ ] Especificación revisada.
- [ ] Preguntas críticas de clarificación resueltas.
- [ ] Arquitectura y dependencias aprobadas.
- [ ] Responsabilidades de módulos definidas.
- [ ] Estrategia de pruebas definida.

## 16. Decisiones técnicas

| Fecha | Decisión | Justificación | Responsable |
|---|---|---|---|
| 2026-11-30 | Separar entrenamiento en notebooks e inferencia online con modelos `.joblib` en FastAPI | Garantiza tiempos de respuesta rápidos en el chat sin bloquear el servidor reentrenando modelos en tiempo real. | Santiago Pérez Calle y Emanuel Ocampo Tobón |
| 2026-12-01 | NLP con TF-IDF + Regresión Logística y NER por gazetteer + regex (sin spaCy) | Modelos livianos y explicables; ver `.claude/decisiones/001-nlp-sin-spacy.md`. | Santiago Pérez Calle |
| 2026-12-01 | Datasets 100% Colombia en COP: 100 destinos reales y 201 hoteles con precios y reseñas sintéticas de demostración | No hay un dataset abierto colombiano con precios en COP; el script `build_datasets.py` es reproducible. | Santiago Pérez Calle |
| 2026-11-30 | Utilizar Web Speech API en el navegador como entrada/salida de voz principal con soporte opcional de Whisper | Permite interacción multimodal gratuita y de baja latencia sin depender obligatoriamente de APIs externas de pago. | Emanuel Ocampo Tobón y Santiago Pérez Calle |

## 17. Resultado esperado

Al finalizar la implementación, el proyecto quedará organizado en una arquitectura modular limpia (`docs/`, `data/`, `models/`, `notebooks/`, `src/backend/`, `src/ml_core/`, `src/frontend/` y `tests/`). La aplicación se ejecutará localmente sirviendo el frontend en React y la API en FastAPI con los modelos ya entrenados cargados en memoria, permitiendo mantener conversaciones naturales en español por texto o voz, formular preguntas aclaratorias cuando falten datos y renderizar tarjetas interactivas de destinos y hoteles que respeten estrictamente el presupuesto del usuario con puntuaciones y justificaciones verificables.