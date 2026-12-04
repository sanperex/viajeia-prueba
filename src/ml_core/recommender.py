"""Módulo 2 — Sistema de Recomendación Híbrido de destinos colombianos.

Combina tres señales:

1. **Contenido (TF-IDF + similitud coseno)** entre el perfil textual del
   viajero (mensaje + estilos + clima) y el documento de cada destino.
2. **Segmentación (K-Means)** de destinos por costo diario, clima y estilo;
   se mide la afinidad del viajero con el centroide del clúster del destino.
3. **Ajuste presupuestal**: premia usar bien el presupuesto sin pasarse.

Regla de negocio RN-01 (no negociable): solo se devuelven destinos con
``costo_diario_cop * dias <= presupuesto_cop``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import silhouette_score
from sklearn.metrics.pairwise import cosine_similarity

from src.ml_core.nlp_engine import STYLE_LEXICON
from src.ml_core.text_utils import DATA_DIR, MODELS_DIR, SPANISH_STOPWORDS, normalize_text, split_pipe

CLIMATES = ["cálido", "templado", "frío", "desértico", "tropical húmedo"]
# Estilos canónicos usados como dimensiones del clustering.
CLUSTER_STYLES = ["playa", "naturaleza", "cultura", "aventura", "descanso", "gastronomía", "montaña",
                  "frío", "familia", "fiesta", "historia", "romántico"]
STYLE_TO_CLIMATE = {"playa": "cálido", "frío": "frío", "montaña": "frío"}
# Pesos de la puntuación híbrida.
W_CONTENT, W_CLUSTER, W_BUDGET = 0.60, 0.25, 0.15
# Palabras de logística del viaje que no describen gustos (ruido para la similitud).
PROFILE_STOPWORDS = SPANISH_STOPWORDS + ["cop", "pesos", "mil", "millones", "millon", "palos", "dias", "dia", "noches",
                                         "noche", "semana", "semanas", "fin", "puente", "tengo", "quiero", "viajar",
                                         "viaje", "lugar", "plan", "recomiendas", "recomiendame", "colombia", "ir",
                                         "algo", "hola", "presupuesto"]


def format_cop(value: float) -> str:
    """Formatea un valor en pesos colombianos: 1500000 -> '$1.500.000'."""
    return "$" + f"{int(round(value)):,}".replace(",", ".")


def destination_document(row: pd.Series) -> str:
    """Documento textual de un destino para TF-IDF (estilos con doble peso)."""
    tags = " ".join(split_pipe(row["estilo_tags"]))
    return " ".join([
        row["nombre"], row["departamento"], row["region"], f"clima {row['clima']}", tags, tags,
        row["descripcion"], " ".join(split_pipe(row["actividades"])),
    ])


def _profile_features(daily_cost: float, climate: str | None, styles: list[str], cost_mean: float,
                      cost_std: float) -> np.ndarray:
    """Vector numérico (costo z-score ponderado + clima one-hot + estilos multi-hot)."""
    cost_z = (np.log(max(daily_cost, 1.0)) - cost_mean) / cost_std
    climate_vec = [1.0 if climate == c else 0.0 for c in CLIMATES]
    style_vec = [1.0 if s in styles else 0.0 for s in CLUSTER_STYLES]
    return np.array([1.5 * cost_z] + climate_vec + style_vec)


class HybridRecommender:
    """Recomendador híbrido: TF-IDF + coseno + K-Means + filtro estricto de presupuesto."""

    def __init__(self, destinos_df: pd.DataFrame, artifacts: dict[str, Any]):
        """Recibe el catálogo y los artefactos entrenados (vectorizador, matriz, k-means...)."""
        self.destinos = destinos_df.reset_index(drop=True)
        self.vectorizer: TfidfVectorizer = artifacts["vectorizer"]
        self.tfidf_matrix = artifacts["tfidf_matrix"]
        self.kmeans: KMeans = artifacts["kmeans"]
        self.cost_mean: float = artifacts["cost_mean"]
        self.cost_std: float = artifacts["cost_std"]
        self.cluster_names: dict[int, str] = artifacts["cluster_names"]
        self.labels = np.asarray(artifacts["labels"])

    # ------------------------------------------------------------------
    # Entrenamiento
    # ------------------------------------------------------------------
    @classmethod
    def fit(cls, destinos_df: pd.DataFrame, n_clusters: int | None = None,
            seed: int = 42) -> tuple["HybridRecommender", dict[str, Any]]:
        """Ajusta TF-IDF y K-Means sobre el catálogo. Devuelve (modelo, métricas).

        Si ``n_clusters`` es None, se elige k en [4, 9] maximizando el coeficiente silhouette.
        """
        destinos = destinos_df.reset_index(drop=True)
        # TF-IDF con unigramas y bigramas, sin tildes y con stopwords en español.
        vectorizer = TfidfVectorizer(preprocessor=normalize_text, stop_words=PROFILE_STOPWORDS,
                                     ngram_range=(1, 2), sublinear_tf=True, min_df=1)
        tfidf_matrix = vectorizer.fit_transform(destinos.apply(destination_document, axis=1))

        log_cost = np.log(destinos["costo_diario_cop"].astype(float))
        cost_mean, cost_std = float(log_cost.mean()), float(log_cost.std())
        features = np.vstack([
            _profile_features(row.costo_diario_cop, row.clima, split_pipe(row.estilo_tags), cost_mean, cost_std)
            for row in destinos.itertuples()
        ])
        silhouettes = {}
        for k in ([n_clusters] if n_clusters else range(4, 10)):
            candidate = KMeans(n_clusters=k, n_init=25, random_state=seed).fit(features)
            silhouettes[k] = float(silhouette_score(features, candidate.labels_))
        n_clusters = max(silhouettes, key=silhouettes.get)
        kmeans = KMeans(n_clusters=n_clusters, n_init=25, random_state=seed)
        labels = kmeans.fit_predict(features)
        cluster_names = cls._name_clusters(destinos, labels)
        metrics = {
            "n_destinos": len(destinos), "n_clusters": n_clusters,
            "silhouette": round(float(silhouette_score(features, labels)), 4),
            "silhouette_por_k": {k: round(v, 4) for k, v in silhouettes.items()},
            "inertia": round(float(kmeans.inertia_), 2), "vocabulario_tfidf": len(vectorizer.vocabulary_),
            "clusters": {cluster_names[k]: int((labels == k).sum()) for k in range(n_clusters)},
        }
        artifacts = {"vectorizer": vectorizer, "tfidf_matrix": tfidf_matrix, "kmeans": kmeans,
                     "cost_mean": cost_mean, "cost_std": cost_std, "cluster_names": cluster_names,
                     "labels": labels}
        return cls(destinos, artifacts), metrics

    @staticmethod
    def _name_clusters(destinos: pd.DataFrame, labels: np.ndarray) -> dict[int, str]:
        """Nombra cada clúster con su nivel de costo, clima dominante y estilos frecuentes."""
        names: dict[int, str] = {}
        global_median = destinos["costo_diario_cop"].median()
        for k in sorted(set(labels)):
            members = destinos[labels == k]
            median_cost = members["costo_diario_cop"].median()
            level = "económico" if median_cost < global_median * 0.9 else ("premium" if median_cost > global_median * 1.25 else "medio")
            climate = members["clima"].mode().iloc[0]
            tags = pd.Series([t for v in members["estilo_tags"] for t in split_pipe(v)]).value_counts()
            names[int(k)] = f"{tags.index[0].capitalize()} y {tags.index[1]} · {climate} · {level}"
        return names

    def save(self, path: Path = MODELS_DIR / "recommender.joblib") -> None:
        """Serializa los artefactos del recomendador con joblib."""
        joblib.dump({"vectorizer": self.vectorizer, "tfidf_matrix": self.tfidf_matrix, "kmeans": self.kmeans,
                     "cost_mean": self.cost_mean, "cost_std": self.cost_std, "cluster_names": self.cluster_names,
                     "labels": self.labels}, path)

    @classmethod
    def load(cls, models_dir: Path = MODELS_DIR, data_dir: Path = DATA_DIR) -> "HybridRecommender":
        """Carga artefactos serializados y el catálogo de destinos."""
        return cls(pd.read_csv(data_dir / "destinos_colombia.csv"), joblib.load(models_dir / "recommender.joblib"))

    # ------------------------------------------------------------------
    # Inferencia
    # ------------------------------------------------------------------
    @staticmethod
    def build_profile_text(context: dict[str, Any], message: str = "") -> str:
        """Texto del perfil del viajero para vectorizar con TF-IDF."""
        styles = context.get("estilos") or []
        # Expansión de consulta: cada estilo suma sus palabras asociadas del léxico NLP.
        expansion = " ".join(" ".join(STYLE_LEXICON.get(s, [])) for s in styles)
        parts = [message, " ".join(styles * 3), expansion]
        if context.get("clima_preferido"):
            parts.append(f"clima {context['clima_preferido']}")
        if context.get("acompanantes") == "familia":
            parts.append("familia")
        if context.get("acompanantes") == "pareja":
            parts.append("romántico")
        return " ".join(p for p in parts if p)

    def _user_cluster_affinity(self, context: dict[str, Any], daily_budget: float) -> np.ndarray:
        """Afinidad (0-1) del viajero con el centroide del clúster de cada destino."""
        styles = context.get("estilos") or []
        climate = context.get("clima_preferido") or next((STYLE_TO_CLIMATE[s] for s in styles if s in STYLE_TO_CLIMATE), None)
        # Se asume que el viajero apunta a gastar ~75% de su capacidad diaria.
        user_vec = _profile_features(daily_budget * 0.75, climate, styles, self.cost_mean, self.cost_std)
        centroid_sims = cosine_similarity(user_vec.reshape(1, -1), self.kmeans.cluster_centers_)[0]
        centroid_sims = (centroid_sims + 1.0) / 2.0  # [-1, 1] -> [0, 1]
        return centroid_sims[self.labels]

    def _candidate_mask(self, context: dict[str, Any]) -> np.ndarray:
        """Filtro geográfico (departamento o zona) si el viajero lo indicó."""
        mask = np.ones(len(self.destinos), dtype=bool)
        if context.get("departamentos_zona"):
            mask &= self.destinos["departamento"].isin(context["departamentos_zona"]).to_numpy()
        elif context.get("region") and context["region"] in set(self.destinos["region"]):
            mask &= (self.destinos["region"] == context["region"]).to_numpy()
        elif context.get("departamento") and not context.get("destino"):
            mask &= (self.destinos["departamento"] == context["departamento"]).to_numpy()
        return mask

    def recommend(self, context: dict[str, Any], message: str = "", top_k: int = 5,
                  exclude: list[str] | None = None, only: str | None = None) -> dict[str, Any]:
        """Devuelve el Top-K de destinos que cumplen RN-01 con puntaje y justificación.

        Args:
            context: perfil acumulado (``presupuesto_cop`` y ``dias`` obligatorios).
            message: mensaje actual del usuario (enriquece el perfil TF-IDF).
            top_k: número máximo de recomendaciones.
            exclude: nombres de destinos a omitir.
            only: si se indica, puntúa únicamente ese destino (búsqueda específica).

        Returns:
            dict con ``items`` (lista de recomendaciones), ``geo_fallback`` (si se
            relajó el filtro geográfico) y ``min_budget_needed`` (si no hubo opciones).
        """
        budget, days = int(context["presupuesto_cop"]), int(context["dias"])
        query_vec = self.vectorizer.transform([self.build_profile_text(context, message)])
        content = cosine_similarity(query_vec, self.tfidf_matrix)[0]
        affinity = self._user_cluster_affinity(context, budget / days)

        costs = self.destinos["costo_diario_cop"].to_numpy() * days
        within_budget = costs <= budget  # RN-01: filtro estricto
        if exclude:
            within_budget &= ~self.destinos["nombre"].isin(exclude).to_numpy()
        if only:
            geo_mask = (self.destinos["nombre"] == only).to_numpy()
        else:
            geo_mask = self._candidate_mask(context)
        geo_fallback = False
        mask = within_budget & geo_mask
        if not mask.any() and geo_mask.any() and within_budget.any() and not only:
            mask, geo_fallback = within_budget, True

        if not mask.any():
            pool = geo_mask if geo_mask.any() else np.ones(len(costs), dtype=bool)
            return {"items": [], "geo_fallback": False, "min_budget_needed": int(costs[pool].min())}

        # La similitud se normaliza contra la mejor opción elegible (escala 0-1 comparable).
        best_content = content[within_budget if only else mask].max()
        content_norm = content / best_content if best_content > 0 else content
        ratio = costs / budget
        budget_fit = np.clip(1.0 - np.abs(ratio - 0.8) / 0.8, 0.0, 1.0)
        hybrid = W_CONTENT * content_norm + W_CLUSTER * affinity + W_BUDGET * budget_fit
        hybrid[~mask] = -1.0
        order = np.argsort(-hybrid)[: min(top_k, int(mask.sum()))]

        items = []
        for idx in order:
            row = self.destinos.iloc[idx]
            total = int(costs[idx])
            items.append({
                "id": int(row["id"]), "nombre": row["nombre"], "departamento": row["departamento"],
                "region": row["region"], "clima": row["clima"], "imagen_url": row["imagen_url"],
                "estilo_tags": split_pipe(row["estilo_tags"]), "actividades": split_pipe(row["actividades"]),
                "mejor_temporada": row["mejor_temporada"], "descripcion": row["descripcion"],
                "costo_diario_cop": int(row["costo_diario_cop"]), "dias": days, "costo_total_cop": total,
                "sobrante_cop": budget - total, "ml_score": round(float(hybrid[idx]) * 100, 1),
                "similitud_coseno": round(float(content[idx]), 4),
                "similitud_relativa": round(float(content_norm[idx]), 4), "afinidad_cluster": round(float(affinity[idx]), 4),
                "cluster": self.cluster_names[int(self.labels[idx])],
                "justificacion": self._justify(row, context, content[idx], affinity[idx], total, budget, days),
            })
        return {"items": items, "geo_fallback": geo_fallback, "min_budget_needed": None}

    def similar_to(self, destino: str, context: dict[str, Any], top_k: int = 3, nearby: bool = False) -> dict[str, Any]:
        """Destinos parecidos a uno dado (coseno entre documentos) dentro del presupuesto.

        Con ``nearby`` se buscan solo en el mismo departamento (planes cercanos para combinar).
        """
        idx = self.destinos.index[self.destinos["nombre"] == destino]
        if len(idx) == 0:
            return self.recommend(context, top_k=top_k)
        doc = self.destinos.iloc[idx[0]]
        message = " ".join(split_pipe(doc["estilo_tags"])) + f" clima {doc['clima']}"
        ctx = {**context, "destino": None, "departamento": doc["departamento"] if nearby else None,
               "region": None, "departamentos_zona": None}
        return self.recommend(ctx, message=message, top_k=top_k, exclude=[destino])

    @staticmethod
    def _justify(row: pd.Series, context: dict[str, Any], content: float, affinity: float,
                 total: int, budget: int, days: int) -> str:
        """Justificación dinámica en lenguaje natural del match."""
        tags = split_pipe(row["estilo_tags"])
        user_styles = [s for s in (context.get("estilos") or []) if s in tags]
        reasons = []
        if user_styles:
            reasons.append(f"coincide con tu gusto por {', '.join(user_styles)}")
        else:
            reasons.append(f"destaca en {', '.join(tags[:2])}")
        if context.get("clima_preferido") and context["clima_preferido"] == row["clima"]:
            reasons.append(f"tiene el clima {row['clima']} que buscas")
        if context.get("acompanantes") == "familia" and "familia" in tags:
            reasons.append("es ideal para ir en familia")
        if context.get("acompanantes") == "pareja" and "romántico" in tags:
            reasons.append("es un plan romántico para ir en pareja")
        text = (f"{row['nombre']} {' y '.join(reasons)} (similitud {content:.2f}, afinidad de clúster {affinity:.0%}). "
                f"{days} días cuestan cerca de {format_cop(total)} por persona y te sobran {format_cop(budget - total)}.")
        return text
