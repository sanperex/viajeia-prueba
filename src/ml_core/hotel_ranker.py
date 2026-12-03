"""Módulo 3 — Motor de Ranking de Hoteles con análisis de sentimiento.

Puntuación final de cada hotel (0-100):

* 60 % **Scoring ponderado** de aspectos: Ubicación 30 %, Calidad-Precio 30 %,
  Servicio 25 %, Limpieza 15 %.
* 30 % **Sentimiento de reseñas**: modelo supervisado TF-IDF + Regresión
  Logística (70 %) combinado con un léxico de polaridad con negaciones (30 %).
* 10 % **Relevancia** TF-IDF entre las preferencias del viajero y las
  etiquetas/reseñas del hotel (p. ej. "piscina", "desayuno", "romántico").

Filtro estricto (RN-01): ``precio_noche_cop * noches <= presupuesto_cop``.
"""

from __future__ import annotations

import random
import re
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.pipeline import Pipeline

from src.ml_core.recommender import format_cop
from src.ml_core.text_utils import DATA_DIR, MODELS_DIR, SPANISH_STOPWORDS, normalize_text, split_pipe

ASPECT_WEIGHTS = {"puntaje_ubicacion": 0.30, "puntaje_calidad_precio": 0.30,
                  "puntaje_servicio": 0.25, "puntaje_limpieza": 0.15}
W_ASPECTS, W_SENTIMENT, W_RELEVANCE = 0.60, 0.30, 0.10
ASPECT_LABELS = {"puntaje_ubicacion": "ubicación", "puntaje_calidad_precio": "calidad-precio",
                 "puntaje_servicio": "servicio", "puntaje_limpieza": "limpieza"}

# ---------------------------------------------------------------------------
# Léxico de polaridad (normalizado, sin tildes)
# ---------------------------------------------------------------------------
POSITIVE_WORDS = {"excelente", "perfecta", "perfecto", "amable", "amables", "atento", "atentos", "limpio", "limpias",
                  "limpia", "comodo", "comodas", "comoda", "impecable", "delicioso", "deliciosa", "hermosa", "hermoso",
                  "espectacular", "encanto", "encanto", "encantó", "recomendado", "bueno", "buena", "buen", "genial",
                  "tranquilo", "agradable", "agradables", "serviciales", "queridos", "reluciente", "economico", "vale"}
NEGATIVE_WORDS = {"sucio", "sucia", "humedad", "lento", "lenta", "pesimo", "pesima", "caro", "costoso", "ruido",
                  "ruidoso", "incomodas", "incomodo", "desordenada", "retirado", "lejana", "dificil", "malo", "mala",
                  "mal", "cerrada", "basico", "quejas", "esperar", "extras", "horrible", "terrible", "olor"}
NEGATIONS = {"no", "nunca", "nada", "ni", "tampoco", "sin"}


def lexicon_sentiment(text: str) -> float:
    """Polaridad léxica en [0, 1] con inversión por negación en ventana de 2 palabras."""
    tokens = normalize_text(text).replace(".", " ").replace(",", " ").split()
    score = 0.0
    hits = 0
    for i, token in enumerate(tokens):
        polarity = 1 if token in POSITIVE_WORDS else (-1 if token in NEGATIVE_WORDS else 0)
        if polarity == 0:
            continue
        if any(t in NEGATIONS for t in tokens[max(0, i - 2):i]):
            polarity *= -1
        score += polarity
        hits += 1
    return 0.5 if hits == 0 else float((score / hits + 1.0) / 2.0)


# ---------------------------------------------------------------------------
# Corpus de sentimiento (frases distintas a las plantillas de reseñas del dataset)
# ---------------------------------------------------------------------------
_ASPECTS = ["la habitación", "el baño", "el desayuno", "el personal", "la atención", "la ubicación", "la piscina",
            "el wifi", "la cama", "la vista", "el restaurante", "la recepción", "el aseo", "el precio", "la terraza"]
_POS_ADJ = ["estuvo excelente", "es muy buena", "nos encantó", "fue espectacular", "es increíble", "estaba impecable",
            "superó las expectativas", "es de diez", "fue muy agradable", "es lo mejor del hotel", "estaba limpísima",
            "vale totalmente la pena", "fue maravillosa", "estaba muy cómoda"]
_NEG_ADJ = ["estuvo terrible", "es muy mala", "fue una decepción", "dejó mucho que desear", "estaba sucia",
            "no funcionaba", "fue pésima", "es muy deficiente", "estaba en mal estado", "no vale lo que cuesta",
            "olía a humedad", "fue horrible", "no estaba limpia", "nos decepcionó"]
_POS_FREE = ["Volvería sin pensarlo", "Totalmente recomendado", "Una experiencia inolvidable", "Nos sentimos como en casa",
             "Todo perfecto", "Muy buena relación calidad precio", "Gente muy querida", "Un lugar mágico",
             "Cinco estrellas", "Nada que reprochar"]
_NEG_FREE = ["No volvería jamás", "No lo recomiendo", "Una pésima experiencia", "Nos cobraron de más",
             "Mucho ruido toda la noche", "Plata perdida", "El peor hotel del viaje", "Nadie nos ayudó",
             "Muy caro para lo que es", "Tuvimos que cambiarnos de hotel"]

SENTIMENT_TEST_SET: list[tuple[str, int]] = [
    ("El hotel es hermoso y el personal súper amable", 1), ("La comida del restaurante es deliciosa", 1),
    ("Excelente atención, muy recomendado", 1), ("La cama era comodísima y dormimos muy bien", 1),
    ("La piscina estaba sucia y nadie la limpiaba", 0), ("El servicio fue pésimo y muy lento", 0),
    ("Demasiado costoso y la habitación olía mal", 0), ("No había agua caliente y el wifi no servía", 0),
    ("Ubicación perfecta frente a la playa", 1), ("Nos trataron muy mal en la recepción", 0),
]


def build_sentiment_corpus(n_samples: int = 3000, seed: int = 7) -> tuple[list[str], list[int]]:
    """Genera frases etiquetadas (1 = positiva, 0 = negativa) sobre aspectos hoteleros."""
    rng = random.Random(seed)
    texts, labels = [], []
    for _ in range(n_samples // 2):
        texts.append(f"{rng.choice(_ASPECTS).capitalize()} {rng.choice(_POS_ADJ)}. {rng.choice(_POS_FREE) if rng.random() < 0.5 else ''}")
        labels.append(1)
        texts.append(f"{rng.choice(_ASPECTS).capitalize()} {rng.choice(_NEG_ADJ)}. {rng.choice(_NEG_FREE) if rng.random() < 0.5 else ''}")
        labels.append(0)
    return [t.strip() for t in texts], labels


def train_sentiment_model(texts: list[str], labels: list[int]) -> Pipeline:
    """Entrena TF-IDF (1-3 gramas, conserva 'no') + Regresión Logística para sentimiento."""
    stopwords = [w for w in SPANISH_STOPWORDS if w not in NEGATIONS]
    model = Pipeline([
        ("tfidf", TfidfVectorizer(preprocessor=normalize_text, stop_words=stopwords, ngram_range=(1, 3),
                                  sublinear_tf=True, min_df=1)),
        ("clf", LogisticRegression(C=3.0, max_iter=2000)),
    ])
    model.fit(texts, labels)
    return model


def split_reviews(resenas_texto: str) -> list[str]:
    """Separa el campo de reseñas ('r1 || r2 || ...') en frases individuales."""
    sentences = []
    for review in str(resenas_texto).split("||"):
        sentences += [s.strip() for s in re.split(r"(?<=\.)\s+", review) if s.strip()]
    return sentences


class HotelRanker:
    """Ranking de hoteles por aspectos ponderados + sentimiento + relevancia, con filtro de presupuesto."""

    def __init__(self, hoteles_df: pd.DataFrame, artifacts: dict[str, Any]):
        """Recibe el catálogo de hoteles y los artefactos (sentimiento precalculado, TF-IDF)."""
        self.hoteles = hoteles_df.reset_index(drop=True)
        self.sentiment_model: Pipeline = artifacts["sentiment_model"]
        self.sentiment_scores = np.asarray(artifacts["sentiment_scores"])
        self.relevance_vectorizer: TfidfVectorizer = artifacts["relevance_vectorizer"]
        self.relevance_matrix = artifacts["relevance_matrix"]

    @classmethod
    def fit(cls, hoteles_df: pd.DataFrame, sentiment_model: Pipeline) -> tuple["HotelRanker", dict[str, Any]]:
        """Precalcula el sentimiento de las reseñas de cada hotel y el índice TF-IDF de relevancia."""
        hoteles = hoteles_df.reset_index(drop=True)
        scores = []
        for text in hoteles["resenas_texto"]:
            sentences = split_reviews(text)
            model_prob = float(np.mean(sentiment_model.predict_proba(sentences)[:, 1]))
            lexicon = float(np.mean([lexicon_sentiment(s) for s in sentences]))
            scores.append(0.7 * model_prob + 0.3 * lexicon)
        docs = (hoteles["tags"].str.replace("|", " ", regex=False) + " " + hoteles["resenas_texto"]).tolist()
        vectorizer = TfidfVectorizer(preprocessor=normalize_text, stop_words=SPANISH_STOPWORDS, sublinear_tf=True)
        matrix = vectorizer.fit_transform(docs)
        artifacts = {"sentiment_model": sentiment_model, "sentiment_scores": np.array(scores),
                     "relevance_vectorizer": vectorizer, "relevance_matrix": matrix}
        aspect_mean = hoteles[list(ASPECT_WEIGHTS)].mean(axis=1)
        metrics = {"n_hoteles": len(hoteles), "sentimiento_medio": round(float(np.mean(scores)), 4),
                   "corr_sentimiento_vs_puntajes": round(float(np.corrcoef(scores, aspect_mean)[0, 1]), 4)}
        return cls(hoteles, artifacts), metrics

    def save(self, path: Path = MODELS_DIR / "hotel_ranker.joblib") -> None:
        """Serializa sentimiento precalculado y el índice de relevancia."""
        joblib.dump({"sentiment_scores": self.sentiment_scores, "relevance_vectorizer": self.relevance_vectorizer,
                     "relevance_matrix": self.relevance_matrix}, path)

    @classmethod
    def load(cls, models_dir: Path = MODELS_DIR, data_dir: Path = DATA_DIR) -> "HotelRanker":
        """Carga el ranker y el modelo de sentimiento serializados."""
        artifacts = joblib.load(models_dir / "hotel_ranker.joblib")
        artifacts["sentiment_model"] = joblib.load(models_dir / "sentiment_model.joblib")
        return cls(pd.read_csv(data_dir / "hoteles_colombia.csv"), artifacts)

    def rank(self, context: dict[str, Any], message: str = "", top_k: int = 5) -> dict[str, Any]:
        """Top-K de hoteles en el destino/departamento del contexto que cumplen el presupuesto.

        Returns:
            dict con ``items`` y ``min_budget_needed`` (precio mínimo si nada cumple).
        """
        budget, nights = int(context["presupuesto_cop"]), int(context.get("noches") or max(int(context["dias"]) - 1, 1))
        if context.get("destino"):
            geo = (self.hoteles["destino"] == context["destino"]).to_numpy()
        else:
            geo = (self.hoteles["departamento"] == context.get("departamento")).to_numpy()
        if not geo.any():
            return {"items": [], "min_budget_needed": None, "no_hotels": True}

        totals = self.hoteles["precio_noche_cop"].to_numpy() * nights
        mask = geo & (totals <= budget)  # RN-01: filtro estricto por presupuesto
        if not mask.any():
            return {"items": [], "min_budget_needed": int(totals[geo].min()), "no_hotels": False}
        query = " ".join([message] + (context.get("estilos") or []) + [context.get("acompanantes") or ""])
        items = self._build_items(mask, nights, query, top_k, budget=budget)
        return {"items": items, "min_budget_needed": None, "no_hotels": False}

    def browse(self, mask: np.ndarray, nights: int = 2, query: str = "", top_k: int = 20) -> list[dict[str, Any]]:
        """Catálogo: hoteles de ``mask`` con el mismo puntaje del ranking pero sin tope de presupuesto."""
        if not mask.any():
            return []
        return self._build_items(mask, nights, query, top_k, budget=None)

    def _build_items(self, mask: np.ndarray, nights: int, query: str, top_k: int,
                     budget: int | None) -> list[dict[str, Any]]:
        """Puntaje final (aspectos 60% + sentimiento 30% + relevancia 10%) y fichas de los Top-K."""
        totals = self.hoteles["precio_noche_cop"].to_numpy() * nights
        aspects = sum(self.hoteles[col].to_numpy() / 10.0 * w for col, w in ASPECT_WEIGHTS.items())
        relevance = cosine_similarity(self.relevance_vectorizer.transform([query or ""]), self.relevance_matrix)[0]
        relevance_norm = relevance / relevance[mask].max() if relevance[mask].max() > 0 else relevance
        final = W_ASPECTS * aspects + W_SENTIMENT * self.sentiment_scores + W_RELEVANCE * relevance_norm
        final = np.where(mask, final, -1.0)
        order = np.argsort(-final)[: min(top_k, int(mask.sum()))]

        items = []
        for idx in order:
            row = self.hoteles.iloc[idx]
            total = int(totals[idx])
            items.append({
                "id": int(row["id"]), "nombre": row["nombre"], "destino": row["destino"],
                "departamento": row["departamento"], "imagen_url": row["imagen_url"], "tags": split_pipe(row["tags"]),
                "precio_noche_cop": int(row["precio_noche_cop"]), "noches": nights, "costo_total_cop": total,
                "sobrante_cop": (budget - total) if budget is not None else 0, "ml_score": round(float(final[idx]) * 100, 1),
                "sentimiento": round(float(self.sentiment_scores[idx]), 4),
                "metricas": {ASPECT_LABELS[c]: float(row[c]) for c in ASPECT_WEIGHTS},
                "resena_destacada": split_reviews(row["resenas_texto"])[0],
                "justificacion": self._justify(row, float(self.sentiment_scores[idx]), total, budget, nights),
            })
        return items

    @staticmethod
    def _justify(row: pd.Series, sentiment: float, total: int, budget: int | None, nights: int) -> str:
        """Justificación personalizada basada en los mejores aspectos y el sentimiento."""
        best = sorted(ASPECT_WEIGHTS, key=lambda c: row[c], reverse=True)[:2]
        aspects_txt = " y ".join(f"{ASPECT_LABELS[c]} ({row[c]:.1f}/10)" for c in best)
        tone = "muy positivas" if sentiment >= 0.75 else ("mayormente positivas" if sentiment >= 0.55 else "mixtas")
        return (f"Sobresale en {aspects_txt}; las reseñas son {tone} ({sentiment:.0%} de sentimiento positivo). "
                f"{nights} noches cuestan {format_cop(total)}"
                + (f" y te quedan {format_cop(budget - total)} de tu presupuesto." if budget is not None else "."))
