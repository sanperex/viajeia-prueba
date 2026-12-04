"""Módulo 1 — Comprensión de Lenguaje Natural (NLP) de ViajaIA.

Contiene:

* ``EntityExtractor``: NER basado en gazetteer (catálogo de destinos y
  departamentos de Colombia) + expresiones regulares en español colombiano
  para presupuesto en COP, duración, estilo, clima y acompañantes.
* ``build_intent_corpus`` / ``train_intent_classifier``: corpus supervisado y
  entrenamiento de un clasificador TF-IDF (palabras + caracteres) con
  Regresión Logística para las intenciones A, B y C.
* ``NLPEngine``: orquesta clasificación + extracción + fusión de contexto y
  decide si hace falta pedir aclaraciones (máximo 2 preguntas, RN-02).
"""

from __future__ import annotations

import difflib
import random
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline

from src.ml_core.text_utils import DATA_DIR, MODELS_DIR, normalize_text

INTENT_DESCRIPTIONS: dict[str, str] = {
    "INTENCION_A": "Exploración",
    "INTENCION_B": "Búsqueda específica",
    "INTENCION_C": "Plan cerrado / Hospedaje",
}

# ---------------------------------------------------------------------------
# Léxicos para extracción de entidades (texto ya normalizado: sin tildes)
# ---------------------------------------------------------------------------
STYLE_LEXICON: dict[str, list[str]] = {
    "playa": ["playa", "playas", "mar", "arena", "costa", "isla", "islas", "caribe", "sol y playa", "bucear", "snorkel"],
    "frío": ["frio", "fria", "clima frio", "paramo", "neblina", "frailejon", "frailejones", "abrigo"],
    "montaña": ["montana", "montanas", "nevado", "nevados", "cerro", "cerros", "sierra", "alta montana"],
    "naturaleza": ["naturaleza", "selva", "bosque", "cascada", "cascadas", "rio", "rios", "aves", "ecoturismo",
                   "ecologico", "fauna", "animales", "paisaje", "paisajes", "verde", "ballenas", "delfines"],
    "cultura": ["cultura", "cultural", "historia", "historico", "colonial", "museo", "museos", "arqueologia",
                "patrimonio", "pueblito", "pueblitos", "arquitectura", "tradiciones", "artesanias"],
    "gastronomía": ["gastronomia", "gastronomico", "comida", "comer", "restaurantes", "platos tipicos", "cocina",
                    "cafe"],
    "aventura": ["aventura", "rafting", "parapente", "extremo", "extremos", "buceo", "senderismo", "caminata",
                 "caminatas", "trekking", "escalada", "kitesurf", "adrenalina", "canopy"],
    "descanso": ["descanso", "descansar", "relajar", "relajarme", "relax", "tranquilo", "tranquila", "desconectar",
                 "desconectarme", "termales", "spa", "paz", "piscina"],
}

CLIMATE_LEXICON: dict[str, list[str]] = {
    "frío": ["frio", "fria", "clima frio", "paramo"],
    "cálido": ["calor", "calido", "caliente", "clima calido", "tierra caliente", "playa"],
    "templado": ["templado", "primaveral", "clima templado", "fresco"],
}

COMPANION_LEXICON: dict[str, list[str]] = {
    "pareja": ["pareja", "novia", "novio", "esposa", "esposo", "mi amor", "luna de miel", "aniversario", "romantico"],
    "familia": ["familia", "hijos", "hijo", "hija", "ninos", "familiar", "mis papas", "mi mama", "mi papa", "abuelos"],
    "amigos": ["amigos", "amigas", "parche", "parceros", "compas", "panas"],
    "solo": ["yo solo", "yo sola", "viajo solo", "viajo sola", "voy solo", "voy sola", "solito", "solita",
             "sola", "mochilero", "mochilera"],
}

NUMBER_WORDS: dict[str, int] = {
    "un": 1, "una": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7,
    "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12, "quince": 15, "veinte": 20, "treinta": 30,
}
HUNDREDS_WORDS: dict[str, int] = {
    "cien": 100, "ciento": 100, "doscientos": 200, "trescientos": 300, "cuatrocientos": 400,
    "quinientos": 500, "seiscientos": 600, "setecientos": 700, "ochocientos": 800, "novecientos": 900,
}

# Zonas turísticas que agrupan varios departamentos.
ZONE_ALIASES: dict[str, dict[str, Any]] = {
    "eje cafetero": {"region": "Eje Cafetero", "departamentos": ["Quindío", "Risaralda", "Caldas"]},
    "zona cafetera": {"region": "Eje Cafetero", "departamentos": ["Quindío", "Risaralda", "Caldas"]},
    "costa caribe": {"region": "Caribe", "departamentos": None},
    "caribe": {"region": "Caribe", "departamentos": None},
    "la costa": {"region": "Caribe", "departamentos": None},
    "pacifico": {"region": "Pacífico", "departamentos": None},
    "llanos": {"region": "Orinoquía", "departamentos": None},
    "llano": {"region": "Orinoquía", "departamentos": None},
    "orinoquia": {"region": "Orinoquía", "departamentos": None},
    "amazonia": {"region": "Amazonía", "departamentos": None},
    "selva amazonica": {"region": "Amazonía", "departamentos": None},
    "santanderes": {"region": "Santanderes", "departamentos": ["Santander", "Norte de Santander"]},
}

# Alias manuales de destinos (normalizados) -> nombre oficial del catálogo.
MANUAL_DESTINATION_ALIASES: dict[str, str] = {
    "cartagena": "Cartagena de Indias", "la heroica": "Cartagena de Indias", "corralito de piedra": "Cartagena de Indias",
    "tayrona": "Parque Nacional Natural Tayrona", "cocora": "Salento y Valle de Cocora",
    "valle de cocora": "Salento y Valle de Cocora", "salento": "Salento y Valle de Cocora",
    "baru": "Playa Blanca, Barú", "playa blanca": "Playa Blanca, Barú", "rosario": "Islas del Rosario",
    "san andres": "San Andrés", "medallo": "Medellín", "medeyin": "Medellín", "medelin": "Medellín", "bogota": "Bogotá", "la nevera": "Bogotá",
    "ciudad perdida": "Ciudad Perdida (Teyuna)", "teyuna": "Ciudad Perdida (Teyuna)",
    "cano cristales": "Caño Cristales (La Macarena)", "la macarena": "Caño Cristales (La Macarena)",
    "tatacoa": "Desierto de la Tatacoa", "parque del cafe": "Armenia y Parque del Café", "armenia": "Armenia y Parque del Café",
    "panaca": "Panaca y Quimbaya", "quimbaya": "Panaca y Quimbaya", "chicamocha": "Cañón del Chicamocha",
    "los nevados": "Parque Nacional Natural Los Nevados", "nevado del ruiz": "Parque Nacional Natural Los Nevados",
    "el cocuy": "Sierra Nevada del Cocuy", "cocuy": "Sierra Nevada del Cocuy", "tota": "Lago de Tota",
    "las lajas": "Santuario de Las Lajas", "ipiales": "Santuario de Las Lajas", "la cocha": "Laguna de la Cocha",
    "gorgona": "Isla Gorgona", "juanchaco": "Juanchaco y Ladrilleros", "ladrilleros": "Juanchaco y Ladrilleros",
    "ibague": "Ibagué y Cañón del Combeima", "combeima": "Ibagué y Cañón del Combeima",
    "rio claro": "Reserva Río Claro", "chicaque": "Parque Natural Chicaque", "tuparro": "Parque Nacional El Tuparro",
    "puerto carreno": "Parque Nacional El Tuparro", "paz de ariporo": "Hato La Aurora (Paz de Ariporo)",
    "ocana": "Ocaña y Los Estoraques", "estoraques": "Ocaña y Los Estoraques", "coveñas": "Tolú y Coveñas",
    "covenas": "Tolú y Coveñas", "tolu": "Tolú y Coveñas", "santa rosa de cabal": "Termales de Santa Rosa de Cabal",
    "mompos": "Mompox", "palenque": "San Basilio de Palenque", "calima": "Lago Calima", "guaviare": "San José del Guaviare",
    "lago calima": "Lago Calima", "isla de providencia": "Providencia", "santa fe": "Santa Fe de Antioquia",
    "napoles": "Hacienda Nápoles (Puerto Triunfo)", "arvi": "Santa Elena y Parque Arví", "los santos": "Mesa de los Santos",
    "playa de belen": "La Playa de Belén", "malaga": "Bahía Málaga", "cocorna": "Cocorná", "san martin": "San Martín de los Llanos",
}
# Alias ambiguos con palabras comunes: solo cuentan tras una preposición de viaje.
AMBIGUOUS_ALIASES = {"jardin", "honda", "pasto", "providencia", "silvia", "la vega", "iza", "santa fe", "florencia"}
TRAVEL_PREFIX = r"(?:a|al|en|para|de|conocer|visitar|hacia|por)\s+"
# Palabras frecuentes que nunca deben corregirse a un destino por similitud.
FUZZY_STOPWORDS = {
    "quiero", "quisiera", "tengo", "hoteles", "hotel", "viajar", "viaje", "conocer", "visitar", "para", "donde",
    "cuanto", "cuantos", "necesito", "millones", "millon", "noches", "semana", "playa", "montana", "naturaleza",
    "cultura", "aventura", "descanso", "familia", "pareja", "amigos", "recomiendas", "recomienda", "hacer",
    "presupuesto", "pesos", "barato", "economico", "dias", "ciudad", "pueblo", "lugar", "lugares", "destino",
    "destinos", "colombia", "clima", "frio", "calido", "gracias", "hola", "buenas", "porque", "mejor", "mejores",
}


@dataclass
class TravelEntities:
    """Entidades extraídas de un mensaje del viajero."""

    presupuesto_cop: int | None = None
    dias: int | None = None
    noches: int | None = None
    destino: str | None = None
    departamento: str | None = None
    region: str | None = None
    departamentos_zona: list[str] | None = None
    estilos: list[str] = field(default_factory=list)
    clima_preferido: str | None = None
    acompanantes: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convierte las entidades a diccionario serializable."""
        return dict(self.__dict__)


class EntityExtractor:
    """Extractor de entidades (NER por gazetteer + regex) para turismo en Colombia."""

    def __init__(self, destinos_df: pd.DataFrame):
        """Construye el gazetteer de destinos y departamentos a partir del catálogo."""
        self.destinos_df = destinos_df
        self.destination_to_department = dict(zip(destinos_df["nombre"], destinos_df["departamento"]))
        self.departments = sorted(destinos_df["departamento"].unique())
        self.destination_aliases = self._build_destination_aliases(destinos_df["nombre"].tolist())
        self.department_aliases = {normalize_text(dep): dep for dep in self.departments}
        self.department_aliases.update({"guajira": "La Guajira", "amazonas": "Amazonas", "choco": "Chocó",
                                        "valle": "Valle del Cauca", "norte de santander": "Norte de Santander"})

    @staticmethod
    def _build_destination_aliases(names: list[str]) -> dict[str, str]:
        """Genera alias normalizados por destino (nombre completo y fragmentos)."""
        aliases: dict[str, str] = {}
        for name in names:
            norm = normalize_text(name)
            aliases[norm] = name
            for part in re.split(r",| y |\(|\)", norm):
                part = part.strip()
                part = re.sub(r"^(parque nacional natural|parque natural|parque nacional|reserva|santuario de)\s+", "", part)
                if len(part) >= 4 and part not in {"islas", "parque", "playa", "valle", "lago", "isla"}:
                    aliases.setdefault(part, name)
        for alias, name in MANUAL_DESTINATION_ALIASES.items():
            if name in names:
                aliases[normalize_text(alias)] = name
        return aliases

    # ---------------------------- presupuesto ----------------------------
    @staticmethod
    def extract_budget(text: str) -> int | None:
        """Extrae el presupuesto en COP desde expresiones colombianas.

        Soporta: "800 mil", "$1.500.000", "1'500.000", "2 millones", "1.5 millones",
        "un millón y medio", "medio millón", "900k", "ochocientos mil", "700000".
        Devuelve ``None`` si no hay un monto plausible (50.000 a 100.000.000 COP).
        """
        t = normalize_text(text)
        candidates: list[float] = []

        # Cifras con millones: "2 millones", "1,5 millones", "2 palos".
        for m in re.finditer(r"(\d+(?:[.,]\d+)?)\s*(?:millones|millon|palos|melones)\b", t):
            value = float(m.group(1).replace(",", "."))
            extra = 0.5 if re.match(r"\s*y\s+medio", t[m.end():]) else 0.0
            candidates.append((value + extra) * 1_000_000)
        # Palabras con millones: "un millón y medio", "dos millones".
        for m in re.finditer(r"\b(un|uno|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez)\s+(?:millones|millon|palos)\b", t):
            extra = 0.5 if re.match(r"\s*y\s+medio", t[m.end():]) else 0.0
            candidates.append((NUMBER_WORDS[m.group(1)] + extra) * 1_000_000)
        if re.search(r"\bmedio\s+millon\b", t):
            candidates.append(500_000)
        # Miles: "800 mil", "900k", "1.200 mil".
        for m in re.finditer(r"(\d+(?:[.,]\d+)?)\s*(?:mil\b|k\b|lucas\b)", t):
            raw = m.group(1)
            value = float(raw.replace(".", "").replace(",", "")) if re.fullmatch(r"\d{1,3}([.,]\d{3})+", raw) else float(raw.replace(",", "."))
            candidates.append(value * 1000)
        # Palabras con miles: "ochocientos mil", "quinientos cincuenta mil".
        for m in re.finditer(r"\b(" + "|".join(HUNDREDS_WORDS) + r")(?:\s+(cincuenta|veinte|treinta|cuarenta))?\s+mil\b", t):
            tens = {"veinte": 20, "treinta": 30, "cuarenta": 40, "cincuenta": 50}.get(m.group(2) or "", 0)
            candidates.append((HUNDREDS_WORDS[m.group(1)] + tens) * 1000)
        # Separadores de miles: "$1.500.000", "1'500.000", "900.000".
        for m in re.finditer(r"\$?\s*(\d{1,3}(?:[.,'’]\d{3})+)(?![.,]?\d)", t):
            candidates.append(float(re.sub(r"[.,'’]", "", m.group(1))))
        # Dígitos planos largos: "700000", "$1500000".
        for m in re.finditer(r"\$?\s*\b(\d{5,9})\b", t):
            candidates.append(float(m.group(1)))

        plausible = [c for c in candidates if 50_000 <= c <= 100_000_000]
        return int(plausible[0]) if plausible else None

    # ------------------------------ duración ------------------------------
    @staticmethod
    def extract_duration(text: str) -> tuple[int | None, int | None]:
        """Extrae (días, noches). "fin de semana"/"puente" = 3 días y 2 noches."""
        t = normalize_text(text)
        dias = noches = None
        number = r"(\d{1,2}|" + "|".join(NUMBER_WORDS) + r")"

        def to_int(token: str) -> int:
            return int(token) if token.isdigit() else NUMBER_WORDS[token]

        if m := re.search(number + r"\s+(?:dias|dia)\b", t):
            dias = to_int(m.group(1))
        if m := re.search(number + r"\s+(?:noches|noche)\b", t):
            noches = to_int(m.group(1))
        t_no_weekend = re.sub(r"fin(es)? de semana|finde|puente( festivo)?", " ", t)
        if dias is None and noches is None:
            if m := re.search(number + r"\s+semanas?\b", t_no_weekend):
                dias = to_int(m.group(1)) * 7
            elif re.search(r"\b(?:una|la|1)\s+semana\b|\bsemana completa\b", t_no_weekend):
                dias = 7
            elif re.search(r"fin(es)? de semana|finde|puente( festivo)?", t):
                dias, noches = 3, 2
            elif re.search(r"\bun dia\b|\bpasadia\b|\bpasar el dia\b", t):
                dias, noches = 1, 1
        if dias is not None and noches is None:
            noches = max(dias - 1, 1)
        if noches is not None and dias is None:
            dias = noches + 1
        if dias is not None and not 1 <= dias <= 60:
            return None, None
        return dias, noches

    # ------------------------------ destino ------------------------------
    def extract_location(self, text: str) -> dict[str, Any]:
        """Detecta destino del catálogo, departamento o zona turística (NER por gazetteer)."""
        t = f" {normalize_text(text)} "
        result: dict[str, Any] = {"destino": None, "departamento": None, "region": None, "departamentos_zona": None}

        # Destinos: se prefiere el alias más largo (más específico).
        for alias in sorted(self.destination_aliases, key=len, reverse=True):
            pattern = (TRAVEL_PREFIX if alias in AMBIGUOUS_ALIASES else r"\b") + re.escape(alias) + r"\b"
            if re.search(pattern, t):
                result["destino"] = self.destination_aliases[alias]
                result["departamento"] = self.destination_to_department[result["destino"]]
                break
        if result["destino"] is None and (fuzzy := self._fuzzy_destination(t)):
            result["destino"] = fuzzy
            result["departamento"] = self.destination_to_department[fuzzy]
        if result["departamento"] is None:
            for alias in sorted(self.department_aliases, key=len, reverse=True):
                if re.search(r"\b" + re.escape(alias) + r"\b", t):
                    result["departamento"] = self.department_aliases[alias]
                    break
        for alias, zone in ZONE_ALIASES.items():
            if re.search(r"\b" + re.escape(alias) + r"\b", t):
                result["region"] = zone["region"]
                result["departamentos_zona"] = zone["departamentos"]
                break
        return result

    def _fuzzy_destination(self, normalized_text: str) -> str | None:
        """Corrige errores de tipeo o de dictado por voz ("medeyin", "cartajena", "barichra").

        Compara grupos de 1 a 3 palabras del mensaje con los alias del catálogo y acepta
        el más parecido si la similitud es alta (difflib >= 0.84). Se ignoran palabras
        cortas y palabras comunes para no inventar destinos.
        """
        words = [w for w in re.findall(r"[a-zñ]+", normalized_text)]
        if not words:
            return None
        candidates = [a for a in self.destination_aliases if len(a) >= 5 and a not in AMBIGUOUS_ALIASES]
        best, best_score = None, 0.0
        for size in (3, 2, 1):
            for i in range(len(words) - size + 1):
                chunk_words = words[i:i + size]
                if any(w in FUZZY_STOPWORDS for w in (chunk_words[0], chunk_words[-1])):
                    continue
                chunk = " ".join(chunk_words)
                if len(chunk) < 5:
                    continue
                for alias in difflib.get_close_matches(chunk, candidates, n=1, cutoff=0.84):
                    score = difflib.SequenceMatcher(None, chunk, alias).ratio()
                    if score > best_score:
                        best, best_score = self.destination_aliases[alias], score
        return best

    def strip_locations(self, text: str) -> str:
        """Quita del texto los nombres de destinos, departamentos y zonas.

        Se usa antes de vectorizar el perfil del viajero: la ubicación ya se aplica
        como filtro, así que dejarla en el texto sesgaría la similitud coseno.
        """
        t = f" {normalize_text(text)} "
        aliases = list(self.destination_aliases) + list(self.department_aliases) + list(ZONE_ALIASES)
        for alias in sorted(aliases, key=len, reverse=True):
            t = re.sub(r"\b" + re.escape(alias) + r"\b", " ", t)
        return re.sub(r"\s+", " ", t).strip()

    # ---------------------------- estilo / otros ----------------------------
    @staticmethod
    def _match_lexicon(text: str, lexicon: dict[str, list[str]]) -> list[str]:
        """Devuelve las claves del léxico cuyas palabras aparecen en el texto."""
        found = []
        for key, words in lexicon.items():
            if any(re.search(r"\b" + re.escape(w) + r"\b", text) for w in words):
                found.append(key)
        return found

    def extract(self, text: str) -> TravelEntities:
        """Ejecuta todos los extractores sobre un mensaje y devuelve ``TravelEntities``."""
        t = normalize_text(text)
        dias, noches = self.extract_duration(text)
        location = self.extract_location(text)
        estilos = self._match_lexicon(t, STYLE_LEXICON)
        climas = self._match_lexicon(t, CLIMATE_LEXICON)
        companions = self._match_lexicon(t, COMPANION_LEXICON)
        clima = climas[0] if climas else ("frío" if "frío" in estilos else None)
        return TravelEntities(
            presupuesto_cop=self.extract_budget(text), dias=dias, noches=noches,
            destino=location["destino"], departamento=location["departamento"], region=location["region"],
            departamentos_zona=location["departamentos_zona"], estilos=estilos, clima_preferido=clima,
            acompanantes=companions[0] if companions else None,
        )


# ---------------------------------------------------------------------------
# Corpus supervisado de intenciones
# ---------------------------------------------------------------------------
_BUDGETS = ["800 mil", "$1.500.000", "2 millones", "un millón y medio", "900.000 pesos", "600 mil COP",
            "3 millones", "1.2 millones", "$700.000", "medio millón", "4 millones", "1'800.000", ""]
_DURATIONS = ["un fin de semana", "3 días", "5 días", "una semana", "4 noches", "el puente festivo", "2 noches",
              "10 días", "dos semanas", ""]
_STYLES = ["playa", "naturaleza", "clima frío", "montaña", "cultura e historia", "buena comida", "aventura",
           "descanso", "pueblos coloniales", "termales", "selva", "desierto", "rafting", "café"]
_COMPANIONS = ["con mi pareja", "con mi familia", "con amigos", "solo", "con mis hijos", "con mi novia", ""]
_PREFIXES = ["", "", "Hola, ", "Buenas, ", "Oye, ", "Parce, ", "Hola ViajaIA, ", "Buenos días, ", "Qué más, "]
_SUFFIXES = ["", "", "", " por favor", " porfa", " gracias", "?", " 🙏"]

_TEMPLATES: dict[str, list[str]] = {
    "INTENCION_A": [
        "No sé a dónde ir, tengo {budget} para {duration}",
        "Tengo {budget} para {duration} de {style}, ¿qué me recomiendas?",
        "Quiero viajar a un lugar de {style} {companion}",
        "Recomiéndame un destino de {style} en Colombia",
        "¿A dónde puedo viajar con {budget}?",
        "Dame ideas para viajar {companion} {duration}",
        "Busco un plan de {style} barato para {duration}",
        "Quiero conocer algún lugar de {style} en {department}",
        "¿Qué destinos me sugieres en {department} para {style}?",
        "Estoy buscando un sitio para {style}, no tengo idea de dónde",
        "Me gustaría salir de viaje {duration}, ¿qué opciones hay?",
        "¿Cuál es el mejor lugar de Colombia para {style}?",
        "Quiero viajar a un lugar frío en {department}",
        "Sugiéreme destinos de {style} que no sean muy caros",
        "Necesito vacaciones {companion}, ¿qué lugares hay de {style}?",
        "Tengo vacaciones {duration} y quiero {style}, ¿adónde voy?",
        "Ayúdame a escoger destino, me gusta la {style}",
        "¿Qué lugares bonitos hay en {department}?",
        "Quiero un viaje de {style} {companion} con {budget}",
        "Ideas de destinos nacionales con {budget}",
    ],
    "INTENCION_B": [
        "Ya voy a {destination}, ¿qué puedo hacer allá?",
        "¿Qué clima hace en {destination}?",
        "¿Qué actividades hay en {destination}?",
        "¿Qué planes me recomiendas en {destination} para {duration}?",
        "¿Cuál es la mejor temporada para ir a {destination}?",
        "Voy a viajar a {destination} con {budget}, ¿qué me recomiendas hacer?",
        "¿Qué lugares visitar en {destination}?",
        "Ya decidí ir a {destination}, ¿qué tours hay?",
        "¿Qué se puede hacer en {destination} {companion}?",
        "¿Cómo es {destination}? ¿vale la pena?",
        "Cuéntame sobre {destination}",
        "¿Qué comer en {destination}?",
        "Viajo a {destination} {duration}, ¿qué me sugieres conocer?",
        "¿Qué sitios turísticos tiene {destination}?",
        "¿Llueve mucho en {destination} en esta época?",
        "Itinerario para {destination} de {duration}",
        "¿Qué hago en {destination} con {budget}?",
        "Ya tengo los tiquetes para {destination}, ¿qué no me puedo perder?",
        "Planes de {style} en {destination}",
        "¿Cuánto cuesta un viaje a {destination} por {duration}?",
    ],
    "INTENCION_C": [
        "Recomiéndame hoteles en {destination}",
        "¿Dónde me puedo quedar en {destination}?",
        "Busco hospedaje en {destination} con {budget}",
        "Ya voy a {destination}, recomiéndame los mejores hoteles con {budget}",
        "Necesito un hostal barato en {destination} para {duration}",
        "¿Cuáles son los mejores hoteles de {destination} para {duration}?",
        "Quiero reservar un hotel en {destination} {companion}",
        "Busco un eco-lodge en {destination}",
        "¿Qué alojamiento me recomiendas en {destination}?",
        "Hoteles con piscina en {destination} {companion}",
        "Dónde dormir en {destination} por {duration} con {budget}",
        "¿Hay glamping en {destination}?",
        "Quiero un hotel boutique en {destination}",
        "Top de hoteles en {destination} que no sean caros",
        "Necesito dónde hospedarme en {destination}",
        "Recomiéndame un hotel bien ubicado en {destination}",
        "Hospedaje económico en {destination} para {duration}",
        "Opciones de hotel en {destination} con desayuno incluido",
        "Quiero quedarme en una cabaña en {destination}",
        "¿Cuál es el hotel con mejores reseñas en {destination}?",
    ],
}


def build_intent_corpus(destinos_df: pd.DataFrame, samples_per_intent: int = 1400,
                        seed: int = 42) -> tuple[list[str], list[str]]:
    """Genera un corpus etiquetado en español colombiano para las 3 intenciones.

    Combina plantillas con slots (destino, departamento, presupuesto, duración,
    estilo, acompañantes) y ruido realista (saludos, minúsculas, sin tildes).
    """
    from src.ml_core.text_utils import strip_accents

    rng = random.Random(seed)
    destinations = destinos_df["nombre"].tolist() + ["Cartagena", "Tayrona", "Salento", "Medellín", "San Andrés", "Cocora"]
    departments = sorted(destinos_df["departamento"].unique()) + ["el Eje Cafetero", "la costa", "los Llanos"]
    texts, labels = [], []
    for intent, templates in _TEMPLATES.items():
        for _ in range(samples_per_intent):
            sentence = rng.choice(templates).format(
                budget=rng.choice(_BUDGETS) or "poca plata", duration=rng.choice(_DURATIONS) or "unos días",
                style=rng.choice(_STYLES), companion=rng.choice(_COMPANIONS),
                destination=rng.choice(destinations), department=rng.choice(departments),
            )
            sentence = rng.choice(_PREFIXES) + sentence + rng.choice(_SUFFIXES)
            if rng.random() < 0.35:
                sentence = sentence.lower()
            if rng.random() < 0.3:
                sentence = strip_accents(sentence)
            texts.append(re.sub(r"\s+", " ", sentence).strip())
            labels.append(intent)
    return texts, labels


# Conjunto de prueba escrito a mano (no proviene de las plantillas).
HANDWRITTEN_TEST_SET: list[tuple[str, str]] = [
    ("Tengo $800.000 COP para un fin de semana de descanso en la naturaleza", "INTENCION_A"),
    ("Tengo $900.000 COP para un fin de semana de naturaleza en el Eje Cafetero", "INTENCION_A"),
    ("Quiero viajar a un lugar frío en Boyacá", "INTENCION_A"),
    ("Quiero ir a la playa", "INTENCION_A"),
    ("No tengo ni idea de adónde viajar en diciembre, algo económico", "INTENCION_A"),
    ("Mi novia y yo queremos un plan romántico, ¿qué nos recomiendas?", "INTENCION_A"),
    ("Busco aventura extrema con 1 millón de pesos", "INTENCION_A"),
    ("¿Qué destinos de selva hay para ir con niños?", "INTENCION_A"),
    ("Ya voy a Cartagena, ¿qué me recomiendas hacer?", "INTENCION_B"),
    ("¿Qué clima hace en Villa de Leyva en agosto?", "INTENCION_B"),
    ("¿Qué actividades puedo hacer en Guatapé?", "INTENCION_B"),
    ("Voy para San Gil el puente, ¿qué deportes extremos hay?", "INTENCION_B"),
    ("¿Cuándo es mejor ir a Caño Cristales?", "INTENCION_B"),
    ("Qué planes hay en Medellín de noche", "INTENCION_B"),
    ("Cuéntame qué hacer en Leticia 4 días", "INTENCION_B"),
    ("Ya voy a Cartagena, recomiéndame los mejores hoteles con $1.200.000 COP", "INTENCION_C"),
    ("¿Dónde me quedo en Salento?", "INTENCION_C"),
    ("Busco hotel barato en Santa Marta para 3 noches", "INTENCION_C"),
    ("Necesito alojamiento en Bogotá cerca de La Candelaria", "INTENCION_C"),
    ("¿Qué hostales buenos hay en Palomino?", "INTENCION_C"),
    ("Recomiéndame un hotel con piscina en Melgar para ir con mi familia", "INTENCION_C"),
    ("hoteles en san andres con 2 millones", "INTENCION_C"),
]


def train_intent_classifier(texts: list[str], labels: list[str]) -> Pipeline:
    """Entrena TF-IDF (palabras 1-2 + caracteres 2-5) + Regresión Logística.

    La unión de n-gramas de caracteres hace al modelo robusto a errores de
    tipeo y a la ausencia de tildes típica de mensajes de chat o de voz.
    """
    features = FeatureUnion([
        ("word", TfidfVectorizer(preprocessor=normalize_text, ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ("char", TfidfVectorizer(preprocessor=normalize_text, analyzer="char_wb", ngram_range=(2, 5),
                                 min_df=3, sublinear_tf=True, max_features=40000)),
    ])
    model = Pipeline([
        ("features", features),
        ("clf", LogisticRegression(C=4.0, max_iter=3000, class_weight="balanced")),
    ])
    model.fit(texts, labels)
    return model


# ---------------------------------------------------------------------------
# Motor NLP de inferencia
# ---------------------------------------------------------------------------
class NLPEngine:
    """Clasifica intención, extrae entidades, fusiona contexto y decide aclaraciones."""

    CONFIDENCE_FOLLOWUP = 0.60  # bajo este umbral un mensaje corto hereda la intención previa

    def __init__(self, intent_model: Pipeline, destinos_df: pd.DataFrame):
        """Recibe el pipeline entrenado de intenciones y el catálogo de destinos."""
        self.intent_model = intent_model
        self.extractor = EntityExtractor(destinos_df)

    @classmethod
    def load(cls, models_dir: Path = MODELS_DIR, data_dir: Path = DATA_DIR) -> "NLPEngine":
        """Carga el clasificador serializado y el catálogo para el gazetteer."""
        model = joblib.load(models_dir / "intent_classifier.joblib")
        destinos = pd.read_csv(data_dir / "destinos_colombia.csv")
        return cls(model, destinos)

    def predict_intent(self, text: str) -> tuple[str, float, dict[str, float]]:
        """Devuelve (intención, confianza, probabilidades por clase)."""
        probas = self.intent_model.predict_proba([text])[0]
        classes = self.intent_model.classes_
        best = int(np.argmax(probas))
        return str(classes[best]), float(probas[best]), {str(c): round(float(p), 4) for c, p in zip(classes, probas)}

    @staticmethod
    def merge_context(context: dict[str, Any], entities: TravelEntities) -> dict[str, Any]:
        """Fusiona entidades nuevas sobre el contexto acumulado de la sesión.

        Los valores nuevos reemplazan a los anteriores; los estilos se acumulan.
        Si el usuario cambia de destino o zona se limpian los campos geográficos viejos.
        """
        merged = dict(context or {})
        new = entities.to_dict()
        if new["destino"] or new["departamento"] or new["region"]:
            for key in ("destino", "departamento", "region", "departamentos_zona"):
                merged[key] = new[key]
        for key in ("presupuesto_cop", "dias", "noches", "clima_preferido", "acompanantes"):
            if new[key] is not None:
                merged[key] = new[key]
        previous_styles = merged.get("estilos") or []
        # Estilos opuestos: el más reciente reemplaza al anterior (playa <-> frío).
        for a, b in (("playa", "frío"), ("frío", "playa")):
            if a in new["estilos"]:
                previous_styles = [s for s in previous_styles if s != b]
        merged["estilos"] = list(dict.fromkeys(previous_styles + new["estilos"]))
        return merged

    @staticmethod
    def clarification_questions(intent: str, ctx: dict[str, Any]) -> tuple[list[str], list[str]]:
        """Calcula las variables faltantes y hasta 2 preguntas cortas (RN-02)."""
        missing: list[str] = []
        if intent == "INTENCION_C" and not (ctx.get("destino") or ctx.get("departamento")):
            missing.append("destino")
        if not ctx.get("presupuesto_cop"):
            missing.append("presupuesto")
        if not ctx.get("dias"):
            missing.append("dias")
        questions_map = {
            "destino": "¿En qué destino de Colombia te quieres hospedar?",
            "presupuesto": "¿Cuánto tienes de presupuesto aproximado en pesos (COP)?",
            "dias": ("¿Cuántas noches te vas a quedar?" if intent == "INTENCION_C"
                     else "¿Cuántos días piensas viajar? (por ejemplo, un fin de semana o 5 días)"),
        }
        return missing, [questions_map[m] for m in missing[:2]]

    def analyze(self, message: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        """Pipeline NLP completo para un turno de conversación.

        Returns:
            dict con ``intent``, ``intent_label``, ``confidence``, ``probabilities``,
            ``entities`` (del mensaje), ``context`` (fusionado), ``missing``,
            ``needs_clarification`` y ``clarification_questions``.
        """
        context = context or {}
        intent, confidence, probas = self.predict_intent(message)
        entities = self.extractor.extract(message)
        previous = context.get("ultima_intencion")
        is_followup = len(normalize_text(message).split()) <= 7 and confidence < self.CONFIDENCE_FOLLOWUP
        # Un mensaje corto que solo responde datos ("2 millones, 4 días") hereda la intención previa.
        if previous and (is_followup or (self._only_answers(message, entities) and previous in INTENT_DESCRIPTIONS)):
            intent = previous
        merged = self.merge_context(context, entities)
        # Si el mensaje nombra un destino concreto ("Medellín", "quiero ir a Medellín con 2 millones"),
        # el usuario ya eligió: se responde sobre ese destino en vez de recomendar otros del país.
        if intent == "INTENCION_A" and entities.destino:
            intent = "INTENCION_B"
        # Sin destino concreto no hay búsqueda específica posible: se trata como exploración.
        if intent == "INTENCION_B" and not merged.get("destino"):
            intent = "INTENCION_A"
        missing, questions = self.clarification_questions(intent, merged)
        merged["ultima_intencion"] = intent
        return {
            "intent": intent, "intent_label": INTENT_DESCRIPTIONS[intent], "confidence": round(confidence, 4),
            "probabilities": probas, "entities": entities.to_dict(), "context": merged,
            "missing": missing, "needs_clarification": bool(missing), "clarification_questions": questions,
        }

    @staticmethod
    def _only_answers(message: str, entities: TravelEntities) -> bool:
        """True si el mensaje solo aporta datos (presupuesto/días) sin pedir algo nuevo."""
        t = normalize_text(message)
        has_data = entities.presupuesto_cop is not None or entities.dias is not None
        asks_new = re.search(r"\b(hotel|hoteles|hosped|alojamiento|quedar|que hacer|clima|recomienda|destino)", t)
        return has_data and not asks_new and len(t.split()) <= 12
