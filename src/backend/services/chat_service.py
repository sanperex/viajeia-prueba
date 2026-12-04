"""Orquestación del flujo conversacional: NLP -> Recomendador o Ranker -> respuesta.

Flujo por intención:

* **A (Exploración)**: requiere presupuesto y días; recomienda Top 5 destinos.
* **B (Búsqueda específica)**: describe el destino elegido y, con presupuesto y
  días, verifica si cabe (RN-01) y sugiere alternativas parecidas.
* **C (Plan cerrado / Hospedaje)**: requiere destino, presupuesto y noches;
  devuelve el Top 5 de hoteles.

Modos rápidos (chips del chat) que evitan preguntas innecesarias:

* ``presupuesto``: "Tengo $X, ¿a dónde voy?" -> asume 3 días si faltan y suma hoteles.
* ``estimacion``: "¿Cuánto necesito para 4 días en Cartagena?" -> desglose de costos + hoteles.
* ``gustos``: "Playa tranquila en pareja, ¿qué me recomiendas?" -> destinos por estilo sin presupuesto.
* ``hoteles``: "Hoteles en Cartagena" -> tarjetas reservables aunque falte presupuesto.

Si faltan datos se responden 1 o 2 preguntas cortas sin tarjetas (RN-02).
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

import pandas as pd

from src.ml_core.hotel_ranker import HotelRanker
from src.ml_core.nlp_engine import NLPEngine
from src.ml_core.recommender import HybridRecommender, format_cop

# Lugares fuera de Colombia que la gente pide seguido (RN: solo turismo nacional).
FOREIGN_PLACES = [
    "paris", "francia", "europa", "españa", "espana", "madrid", "barcelona", "italia", "roma",
    "londres", "miami", "nueva york", "new york", "estados unidos", "orlando", "cancun", "mexico",
    "peru", "machu picchu", "cusco", "ecuador", "galapagos", "brasil", "rio de janeiro", "argentina",
    "buenos aires", "chile", "punta cana", "republica dominicana", "aruba", "curazao", "panama",
    "japon", "tokio", "dubai", "venezuela", "costa rica", "cuba", "disney",
]


# Preguntas de costo ("¿cuánto necesito?") y de recomendación ("¿a dónde voy?").
ASKS_COST = re.compile(r"\bcuant[oa]s?\b.*\b(presupuesto|dinero|plata|necesito|cuesta|cuestan|vale|sale|gasto|costaria|cobran)\b"
                       r"|\bque presupuesto\b")
ASKS_WHERE = re.compile(r"\b(a donde|adonde|donde (ir|viajar|voy|me recomiendas)|que destinos?|recomiendas|recomiendame|"
                        r"recomienda|sugieres|sugiereme|opciones|ideas)\b")
ASKS_ACTIVITIES = re.compile(r"\b(que hacer|que hago|que puedo hacer|planes?|actividades|sitios|lugares|tours?|"
                             r"que visitar|que conocer|imperdibles?|no me puedo perder)\b")
# Reparto aproximado del costo diario de un viaje en Colombia.
BUDGET_SPLIT = (("Hospedaje", 0.40), ("Alimentación", 0.30), ("Transporte local", 0.15), ("Actividades", 0.15))
DEFAULT_DAYS = 3
OPEN_BUDGET = 100_000_000  # "sin tope" para mostrar opciones cuando el usuario aún no da presupuesto


def _round_cop(value: float) -> int:
    """Redondea a miles de pesos para que el desglose se lea limpio."""
    return int(round(value / 1000.0) * 1000)


def _normalize(text: str) -> str:
    """Minúsculas y sin tildes para comparar palabras."""
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


class ChatService:
    """Coordina los modelos de ML para responder un turno del chat."""

    def __init__(self, nlp: NLPEngine, recommender: HybridRecommender, ranker: HotelRanker):
        """Recibe los tres motores ya cargados en memoria (sin reentrenar)."""
        self.nlp = nlp
        self.recommender = recommender
        self.ranker = ranker
        self.destinos: pd.DataFrame = recommender.destinos

    # ------------------------------------------------------------------
    def handle(self, message: str, context: dict[str, Any]) -> dict[str, Any]:
        """Procesa un mensaje y devuelve el diccionario compatible con ``ChatResponse``."""
        analysis = self.nlp.analyze(message, context)
        ctx = analysis["context"]
        ctx["turnos"] = int(ctx.get("turnos") or 0) + 1
        intent = analysis["intent"]
        clean_message = self.nlp.extractor.strip_locations(message)
        shortcut = self._shortcut_reply(message, analysis["entities"])
        mode = "conversacion" if shortcut else self._detect_mode(_normalize(message), intent, ctx)

        if mode != "estandar":
            analysis["needs_clarification"], analysis["clarification_questions"] = False, []
        if shortcut:
            reply, cards, suggestions = shortcut
        elif mode == "estimacion":
            intent = ctx["ultima_intencion"] = "INTENCION_B"
            reply, cards, suggestions = self._handle_estimate(ctx)
        elif mode == "hoteles":
            reply, cards, suggestions = self._handle_hotels(analysis, ctx, clean_message, open_budget=True)
        elif mode == "gustos":
            reply, cards, suggestions = self._handle_tastes(ctx, clean_message)
        elif mode == "presupuesto":
            ctx["dias"] = DEFAULT_DAYS
            reply, cards, suggestions = self._handle_exploration(analysis, ctx, clean_message, assumed_days=True)
        elif intent == "INTENCION_C":
            reply, cards, suggestions = self._handle_hotels(analysis, ctx, clean_message)
        elif intent == "INTENCION_B":
            reply, cards, suggestions = self._handle_specific(analysis, ctx, message)
        else:
            reply, cards, suggestions = self._handle_exploration(analysis, ctx, clean_message)

        return {
            "reply": reply, "intent": intent, "intent_label": analysis["intent_label"],
            "confidence": analysis["confidence"], "needs_clarification": analysis["needs_clarification"],
            "clarification_questions": analysis["clarification_questions"], "cards": cards,
            "context": ctx, "entities": analysis["entities"], "suggestions": suggestions, "mode": mode,
        }

    def _detect_mode(self, text: str, intent: str, ctx: dict[str, Any]) -> str:
        """Elige el modo de respuesta según lo que pide el usuario y los datos que ya hay."""
        place = ctx.get("destino") or ctx.get("departamento")
        if ASKS_COST.search(text) and ctx.get("destino"):
            return "estimacion"
        if intent == "INTENCION_C" and place and not (ctx.get("presupuesto_cop") and (ctx.get("dias") or ctx.get("noches"))):
            return "hoteles"
        if intent == "INTENCION_A" and ctx.get("presupuesto_cop") and not ctx.get("dias") and ASKS_WHERE.search(text):
            return "presupuesto"
        if (intent == "INTENCION_A" and not ctx.get("presupuesto_cop") and (ctx.get("estilos") or ctx.get("acompanantes"))
                and (ASKS_WHERE.search(text) or (ctx.get("estilos") and ctx.get("acompanantes")))):
            return "gustos"
        return "estandar"

    # ------------------------------------------------------------------
    @staticmethod
    def _shortcut_reply(message: str, entities: dict[str, Any]) -> tuple[str, list, list[str]] | None:
        """Respuestas fijas para saludos, agradecimientos y destinos fuera de Colombia."""
        text = _normalize(message)
        has_data = any(entities.get(k) for k in ("presupuesto_cop", "dias", "noches", "destino",
                                                  "departamento", "region", "estilos"))
        starters = ["Tengo $1.000.000 para 4 días de playa", "Un fin de semana frío en Boyacá",
                    "Hoteles en Cartagena con $1.200.000"]
        foreign = next((place for place in FOREIGN_PLACES if re.search(rf"\b{place}\b", text)), None)
        if foreign and not entities.get("destino") and not entities.get("departamento"):
            return (f"Solo recomiendo destinos dentro de Colombia, así que no puedo ayudarte con "
                    f"{foreign.title()}. Si quieres, te busco algo parecido aquí: playa, montaña, "
                    f"ciudad o naturaleza.", [], starters)
        if has_data or len(text.split()) > 6:
            return None
        if re.search(r"\b(gracias|muchas gracias|chao|adios|hasta luego|bye)\b", text):
            return ("¡Con gusto! Cuando quieras planear otro viaje por Colombia, aquí estoy. 🇨🇴", [], starters)
        if re.search(r"\b(hola|buenas|buenos dias|buenas tardes|buenas noches|hey|que tal|saludos)\b", text):
            return ("¡Hola! Soy ViajaIA. Cuéntame tu presupuesto en pesos, cuántos días tienes y qué te "
                    "gusta (playa, montaña, cultura…) y te recomiendo destinos y hoteles en Colombia.",
                    [], starters)
        return None

    @staticmethod
    def _profile_summary(ctx: dict[str, Any]) -> str:
        """Frase corta con lo que el asistente ya entendió del viaje."""
        parts = []
        if ctx.get("presupuesto_cop"):
            parts.append(f"{format_cop(ctx['presupuesto_cop'])} COP")
        if ctx.get("dias"):
            parts.append(f"{ctx['dias']} días")
        if ctx.get("destino") or ctx.get("region") or ctx.get("departamento"):
            parts.append(ctx.get("destino") or ctx.get("region") or ctx.get("departamento"))
        if ctx.get("estilos"):
            parts.append(", ".join(ctx["estilos"]))
        if ctx.get("acompanantes"):
            parts.append(f"en {ctx['acompanantes']}" if ctx["acompanantes"] in {"pareja", "familia"} else f"con {ctx['acompanantes']}" if ctx["acompanantes"] == "amigos" else "solo")
        return " · ".join(parts)

    def _clarify(self, analysis: dict[str, Any], ctx: dict[str, Any], intro: str) -> tuple[str, list, list[str]]:
        """Respuesta de aclaración con máximo 2 preguntas y chips de ejemplo."""
        summary = self._profile_summary(ctx)
        known = f" Hasta ahora tengo: {summary}." if summary else ""
        questions = " ".join(analysis["clarification_questions"])
        suggestions = []
        if "presupuesto" in analysis["missing"] or "dias" in analysis["missing"]:
            suggestions = ["Tengo $1.000.000 para 4 días", "800 mil para un fin de semana", "2 millones para una semana"]
        if "destino" in analysis["missing"]:
            suggestions = ["En Cartagena", "En Salento", "En Villa de Leyva"]
        return f"{intro}{known} {questions}".strip(), [], suggestions

    # ------------------------------ Intención A ------------------------------
    def _handle_exploration(self, analysis: dict[str, Any], ctx: dict[str, Any], message: str,
                            assumed_days: bool = False):
        """Exploración: Top 5 destinos dentro del presupuesto + hoteles que caben en lo que sobra."""
        if analysis["needs_clarification"]:
            return self._clarify(analysis, ctx, "¡Qué buen plan! Te ayudo a encontrar el destino ideal en Colombia.")
        result = self.recommender.recommend(ctx, message=message, top_k=5)
        if not result["items"]:
            return (f"Con {format_cop(ctx['presupuesto_cop'])} COP para {ctx['dias']} días no encontré destinos que "
                    f"quepan en tu presupuesto. El más económico de esa búsqueda requiere unos "
                    f"{format_cop(result['min_budget_needed'])} COP. ¿Quieres ajustar el presupuesto o los días?",
                    [], ["Subir el presupuesto a " + format_cop(result["min_budget_needed"]), "Mejor un fin de semana"])
        cards = [self._destination_card(item, ctx) for item in result["items"]]
        note = " No había opciones en esa zona con tu presupuesto, así que amplié la búsqueda a todo el país." if result["geo_fallback"] else ""
        top = result["items"][0]["nombre"]
        # Hoteles del primer destino que tenga hospedaje: lo que queda tras comida, transporte y actividades.
        hotels, hotel_place = [], None
        for item in result["items"]:
            other_costs = int(item["costo_total_cop"] * (1 - BUDGET_SPLIT[0][1]))
            hotels = self._hotel_cards(item["nombre"], int(ctx["presupuesto_cop"]) - other_costs,
                                       max(int(ctx["dias"]) - 1, 1), ctx, top_k=2)
            if hotels:
                hotel_place = item["nombre"]
                break
        count = "este es el destino" if len(cards) == 1 else f"estos son los {len(cards)} destinos"
        days_note = f" Asumí {DEFAULT_DAYS} días; dime si son más o menos." if assumed_days else ""
        hotel_note = f" También te dejo hoteles en {hotel_place} que puedes reservar." if hotels else ""
        reply = (f"Listo, con tu perfil ({self._profile_summary(ctx)}) {count} con mejor match "
                 f"según el modelo. Todos caben en tu presupuesto.{note} Mi favorito es {top}.{hotel_note}{days_note}")
        return reply, cards + hotels, [f"Hoteles en {top}", f"¿Qué hacer en {top}?", "Algo más económico"]

    # ------------------------------ Modo gustos ------------------------------
    def _handle_tastes(self, ctx: dict[str, Any], message: str):
        """Recomienda por estilo/compañía aunque no haya presupuesto (precios de referencia)."""
        days = int(ctx.get("dias") or DEFAULT_DAYS)
        probe = {**ctx, "presupuesto_cop": OPEN_BUDGET, "dias": days}
        items = self.recommender.recommend(probe, message=message, top_k=4)["items"]
        cards = [self._destination_card(item, probe, open_budget=True) for item in items]
        if not cards:
            return self._clarify({"clarification_questions": [], "missing": ["presupuesto"]}, ctx,
                                 "No encontré destinos con ese estilo.")
        top = cards[0]["title"]
        reply = (f"Según lo que buscas ({self._profile_summary(ctx)}) estos destinos encajan mejor. Los precios son "
                 f"de referencia para {days} días por persona. Si me dices tu presupuesto, filtro solo los que te alcanzan.")
        return reply, cards, [f"Hoteles en {top}", f"¿Cuánto necesito para {days} días en {top}?", "Tengo $1.500.000"]

    # ------------------------------ Modo estimación ------------------------------
    def _handle_estimate(self, ctx: dict[str, Any]):
        """Desglosa cuánto cuesta ir a un destino: hospedaje, comida, transporte y actividades."""
        est = self.estimate_trip(ctx["destino"], int(ctx.get("dias") or DEFAULT_DAYS), ctx.get("noches"),
                                 estilos=ctx.get("estilos"), ctx=ctx)
        days, name, total = est["dias"], est["destino"], est["total_cop"]
        parts = ", ".join(f"{item['label'].lower()} {format_cop(item['value_cop'])}" for item in est["desglose"])
        hotels = est["hoteles"]
        reply = (f"Para {days} días en {name} calcula unos {format_cop(total)} COP por persona: {parts}. "
                 f"{est['nota']} {'Te dejo hoteles que encajan con ese cálculo.' if hotels else ''}")
        return reply.strip(), est["cards"] + hotels, [f"Tengo {format_cop(total)} para {days} días en {name}",
                                                      f"Hoteles en {name}", f"¿Qué hacer en {name}?"]

    def estimate_trip(self, destino: str, dias: int, noches: int | None = None, estilos: list[str] | None = None,
                      ctx: dict[str, Any] | None = None) -> dict[str, Any]:
        """Presupuesto estimado por persona para ``dias`` en ``destino`` (nombre exacto del dataset).

        Hospedaje = percentil 40 del precio por noche de sus hoteles (o 40% del costo diario si no hay);
        alimentación 30%, transporte local 15% y actividades 15% del costo diario del destino.
        """
        row = self.destinos[self.destinos["nombre"] == destino].iloc[0]
        days = int(dias)
        nights = int(noches or max(days - 1, 1))
        base = int(row["costo_diario_cop"]) * days
        hotel_prices = self.ranker.hoteles.loc[self.ranker.hoteles["destino"] == row["nombre"], "precio_noche_cop"]
        lodging = _round_cop(hotel_prices.quantile(0.4) * nights) if len(hotel_prices) else _round_cop(base * BUDGET_SPLIT[0][1])
        breakdown = [{"label": f"Hospedaje ({nights} noches)", "value_cop": lodging}]
        breakdown += [{"label": label, "value_cop": _round_cop(base * share)} for label, share in BUDGET_SPLIT[1:]]
        total = sum(item["value_cop"] for item in breakdown)

        probe = {**(ctx or {}), "presupuesto_cop": max(total, base), "dias": days, "estilos": estilos or []}
        scored = self.recommender.recommend(probe, message=" ".join(estilos or []), top_k=1, only=row["nombre"])["items"]
        cards = []
        if scored:
            card = self._destination_card(scored[0], probe, open_budget=True)
            card.update(estimated_cost_cop=total, budget_cop=total,
                        cost_breakdown=breakdown + [{"label": "Total estimado", "value_cop": total}])
            cards.append(card)
        return {"destino": row["nombre"], "departamento": row["departamento"], "region": row["region"], "dias": days,
                "noches": nights, "costo_diario_cop": int(row["costo_diario_cop"]), "desglose": breakdown,
                "total_cop": total, "nota": "No incluye tiquetes desde tu ciudad.", "cards": cards,
                "hoteles": self._hotel_cards(row["nombre"], int(lodging * 1.25), nights, ctx or {}, top_k=3)}

    # ------------------------------ Catálogo ------------------------------
    def resolve_destino(self, text: str) -> str | None:
        """Nombre exacto del destino a partir de texto libre ("cartagena" -> "Cartagena de Indias")."""
        exact = self.destinos[self.destinos["nombre"].map(_normalize) == _normalize(text.strip())]
        if len(exact):
            return exact.iloc[0]["nombre"]
        return self.nlp.extractor.extract_location(text).get("destino")

    def browse_hotels(self, destino: str | None = None, departamento: str | None = None, region: str | None = None,
                      max_precio_noche: int | None = None, estilo: str | None = None, noches: int = 2,
                      limit: int = 20) -> list[dict[str, Any]]:
        """Hoteles filtrados por lugar, precio por noche y estilo, ordenados por el puntaje del ranker."""
        hotels = self.ranker.hoteles
        mask = pd.Series(True, index=hotels.index)
        if destino:
            name = self.resolve_destino(destino)
            mask &= hotels["destino"] == name if name else False
        if departamento:
            mask &= hotels["departamento"].map(_normalize) == _normalize(departamento)
        if region:
            regions = dict(zip(self.destinos["nombre"], self.destinos["region"]))
            mask &= hotels["destino"].map(lambda d: _normalize(regions.get(d, ""))) == _normalize(region)
        if max_precio_noche:
            mask &= hotels["precio_noche_cop"] <= max_precio_noche
        if estilo:
            mask &= hotels["tags"].map(_normalize).str.contains(_normalize(estilo), regex=False)
        items = self.ranker.browse(mask.to_numpy(), nights=noches, query=estilo or "", top_k=limit)
        return [self._hotel_card(item, {}, open_budget=True) for item in items]

    def hotel_card(self, hotel_id: int, noches: int = 2) -> dict[str, Any] | None:
        """Ficha de un hotel por id (la usan las reservas para no confiar en datos del navegador)."""
        mask = (self.ranker.hoteles["id"] == hotel_id).to_numpy()
        items = self.ranker.browse(mask, nights=noches, top_k=1)
        return self._hotel_card(items[0], {}, open_budget=True) if items else None

    def destino_info(self, nombre: str) -> dict[str, Any] | None:
        """Clima y región de un destino (para el checklist del viaje)."""
        rows = self.destinos[self.destinos["nombre"] == nombre]
        return rows.iloc[0].to_dict() if len(rows) else None

    def _hotel_cards(self, destino: str, budget: int, nights: int, ctx: dict[str, Any], top_k: int = 3) -> list[dict]:
        """Hoteles de un destino que caben en ``budget``; si ninguno cabe, devuelve lista vacía."""
        if budget <= 0:
            return []
        probe = {"destino": destino, "presupuesto_cop": budget, "noches": nights,
                 "estilos": ctx.get("estilos") or [], "acompanantes": ctx.get("acompanantes")}
        result = self.ranker.rank(probe, top_k=top_k)
        return [self._hotel_card(item, probe) for item in result["items"]]

    # ------------------------------ Intención B ------------------------------
    def _handle_specific(self, analysis: dict[str, Any], ctx: dict[str, Any], message: str = ""):
        """Búsqueda específica: información del destino y verificación presupuestal.

        Si el usuario pregunta qué hacer (planes, actividades, sitios) se listan hasta 8 imperdibles.
        """
        row = self.destinos[self.destinos["nombre"] == ctx["destino"]].iloc[0]
        acts = row["actividades"].split("|")
        how_many = 8 if ASKS_ACTIVITIES.search(_normalize(message)) else 4
        info = (f"{row['nombre']} ({row['departamento']}) tiene clima {row['clima']}. {row['descripcion']} "
                f"Imperdibles: {', '.join(acts[:how_many])}. La mejor temporada es {row['mejor_temporada']}.")
        if analysis["needs_clarification"]:
            # Aunque falten datos se muestra el destino pedido y sus mejores hoteles (precios de referencia).
            days = int(ctx.get("dias") or DEFAULT_DAYS)
            probe = {**ctx, "presupuesto_cop": OPEN_BUDGET, "dias": days}
            scored = self.recommender.recommend(probe, message=" ".join(ctx.get("estilos") or []), top_k=1,
                                                only=row["nombre"])["items"]
            cards = [self._destination_card(i, probe, open_budget=True) for i in scored]
            cards += self._hotel_cards(row["nombre"], OPEN_BUDGET, max(days - 1, 1), ctx, top_k=3)
            text, _, _ = self._clarify(analysis, ctx, info + " Para armarte el plan con costos:")
            return text, cards, [f"Tengo $1.000.000 para {days} días en {row['nombre']}",
                                 f"¿Cuánto necesito para {days} días en {row['nombre']}?", f"Hoteles en {row['nombre']}"]
        days, budget = int(ctx["dias"]), int(ctx["presupuesto_cop"])
        total = int(row["costo_diario_cop"]) * days
        fits = total <= budget
        # Si le alcanza: planes cercanos del mismo departamento. Si no: destinos parecidos que sí le alcancen.
        related = self.recommender.similar_to(row["nombre"], ctx, top_k=2, nearby=fits)
        similar = [] if fits and related["geo_fallback"] else related["items"]
        cards = []
        if fits:  # RN-01
            scored = self.recommender.recommend(ctx, message=" ".join(ctx.get("estilos") or []), top_k=1,
                                                only=row["nombre"])["items"]
            cards += [self._destination_card(i, ctx) for i in scored]
            reply = (f"{info} Con {format_cop(budget)} COP te alcanza: {days} días cuestan cerca de {format_cop(total)} "
                     f"por persona. Te dejo hoteles que encajan y planes cercanos para combinar.")
        else:
            reply = (f"{info} Ojo: {days} días allí cuestan cerca de {format_cop(total)} COP por persona y superan tu "
                     f"presupuesto de {format_cop(budget)}. Te muestro destinos parecidos que sí te alcanzan.")
        cards += self._hotel_cards(row["nombre"], max(budget - int(total * (1 - BUDGET_SPLIT[0][1])), 0),
                                   max(days - 1, 1), ctx, top_k=3)
        cards += [self._destination_card(i, ctx) for i in similar]
        return reply, cards, [f"Hoteles en {row['nombre']}", "Otro destino parecido", "Cambiar presupuesto"]

    # ------------------------------ Intención C ------------------------------
    def _handle_hotels(self, analysis: dict[str, Any], ctx: dict[str, Any], message: str, open_budget: bool = False):
        """Plan cerrado: Top 5 hoteles por sentimiento + scoring ponderado.

        Con ``open_budget`` muestra los mejores hoteles del lugar aunque falten presupuesto o noches.
        """
        place = ctx.get("destino") or ctx.get("departamento")
        if analysis["needs_clarification"]:
            intro = f"¡De una! Busco dónde quedarte en {place}." if place else "¡De una! Te ayudo con el hospedaje."
            return self._clarify(analysis, ctx, intro)
        if open_budget:
            nights = int(ctx.get("noches") or max(int(ctx.get("dias") or DEFAULT_DAYS) - 1, 1))
            probe = {**ctx, "presupuesto_cop": ctx.get("presupuesto_cop") or OPEN_BUDGET, "noches": nights}
            result = self.ranker.rank(probe, message=message, top_k=6)
            if result.get("no_hotels"):
                return (f"Todavía no tengo hoteles registrados en {place}. ¿Te muestro hoteles en un destino cercano?",
                        [], ["Hoteles en Cartagena", "Hoteles en Medellín", "Hoteles en Bogotá"])
            if not result["items"]:  # presupuesto habitual muy bajo: se muestran los más económicos
                probe["presupuesto_cop"] = OPEN_BUDGET
                result = self.ranker.rank(probe, message=message, top_k=6)
            cards = [self._hotel_card(item, probe, open_budget=not ctx.get("presupuesto_cop")) for item in result["items"]]
            reply = (f"Estos son los mejores hoteles en {place}. Precios para {nights} noches; toca uno para ver el "
                     f"detalle y reservarlo. Si me dices tu presupuesto, dejo solo los que te alcanzan.")
            return reply, cards, [f"Tengo $1.000.000 para {nights} noches en {place}", f"¿Qué hacer en {place}?",
                                  f"¿Cuánto necesito para {nights + 1} días en {place}?"]
        result = self.ranker.rank(ctx, message=message, top_k=5)
        nights = int(ctx.get("noches") or max(int(ctx["dias"]) - 1, 1))
        if result.get("no_hotels"):
            return (f"Todavía no tengo hoteles registrados en {place}. ¿Te muestro hoteles en un destino cercano?",
                    [], ["Hoteles en Cartagena", "Hoteles en Medellín", "Hoteles en Bogotá"])
        if not result["items"]:
            return (f"Con {format_cop(ctx['presupuesto_cop'])} COP para {nights} noches no hay hoteles en {place} dentro "
                    f"del presupuesto. El más económico cuesta {format_cop(result['min_budget_needed'])} COP en total. "
                    f"¿Ajustamos noches o presupuesto?", [], ["Solo 1 noche", "Subir presupuesto"])
        cards = [self._hotel_card(item, ctx) for item in result["items"]]
        count = "Este es el mejor hospedaje" if len(cards) == 1 else f"Estos son los {len(cards)} mejores hospedajes"
        reply = (f"{count} en {place} para {nights} noches con "
                 f"{format_cop(ctx['presupuesto_cop'])} COP. Los ordené combinando ubicación, calidad-precio, "
                 f"servicio, limpieza y el sentimiento de las reseñas.")
        return reply, cards, [f"¿Qué hacer en {place}?", "Algo más económico", "Ver otro destino"]

    # ------------------------------ Tarjetas ------------------------------
    @staticmethod
    def _destination_card(item: dict[str, Any], ctx: dict[str, Any], open_budget: bool = False) -> dict[str, Any]:
        """Convierte una recomendación de destino en ``RecommendationCard``.

        Con ``open_budget`` el presupuesto es solo referencia: no se muestra "te sobra".
        """
        budget = item["costo_total_cop"] if open_budget else int(ctx["presupuesto_cop"])
        card = {
            "id": item["id"], "type": "destino", "title": item["nombre"],
            "subtitle": f"{item['departamento']} · {item['region']}", "image_url": item["imagen_url"],
            "ml_score": max(0.0, min(100.0, item["ml_score"])), "estimated_cost_cop": item["costo_total_cop"],
            "budget_cop": budget, "remaining_cop": budget - item["costo_total_cop"],
            "cost_breakdown": [
                {"label": "Costo diario por persona", "value_cop": item["costo_diario_cop"]},
                {"label": f"Total {item['dias']} días", "value_cop": item["costo_total_cop"]},
                {"label": "Te sobra", "value_cop": budget - item["costo_total_cop"]},
            ],
            "tags": item["estilo_tags"], "clima": item["clima"], "justification": item["justificacion"],
            "metrics": {"similitud": round(min(item["similitud_relativa"], 1.0) * 100, 1),
                        "afinidad_cluster": round(item["afinidad_cluster"] * 100, 1)},
            "actividades": item["actividades"][:4], "mejor_temporada": item["mejor_temporada"],
            "cluster": item["cluster"], "rating": round(3.5 + max(0.0, min(100.0, item["ml_score"])) / 100 * 1.5, 1),
            "days": item["dias"], "price_per_day_cop": item["costo_diario_cop"],
        }
        if open_budget:
            card["cost_breakdown"] = card["cost_breakdown"][:2]
        return card

    @staticmethod
    def _hotel_card(item: dict[str, Any], ctx: dict[str, Any], open_budget: bool = False) -> dict[str, Any]:
        """Convierte un hotel rankeado en ``RecommendationCard`` (calificación 0-5 desde los aspectos)."""
        budget = item["costo_total_cop"] if open_budget else int(ctx["presupuesto_cop"])
        aspects = list(item["metricas"].values())
        card = {
            "id": item["id"], "type": "hotel", "title": item["nombre"],
            "subtitle": f"{item['destino']} · {item['departamento']}", "image_url": item["imagen_url"],
            "ml_score": max(0.0, min(100.0, item["ml_score"])), "estimated_cost_cop": item["costo_total_cop"],
            "budget_cop": budget, "remaining_cop": budget - item["costo_total_cop"],
            "cost_breakdown": [
                {"label": "Precio por noche", "value_cop": item["precio_noche_cop"]},
                {"label": f"Total {item['noches']} noches", "value_cop": item["costo_total_cop"]},
                {"label": "Te sobra", "value_cop": budget - item["costo_total_cop"]},
            ],
            "tags": item["tags"], "justification": item["justificacion"],
            "metrics": {**item["metricas"], "sentimiento": round(item["sentimiento"] * 10, 1)},
            "highlight_review": item["resena_destacada"],
            "rating": round(sum(aspects) / len(aspects) / 2, 1), "nights": item["noches"],
            "price_per_night_cop": item["precio_noche_cop"],
        }
        if open_budget:
            card["cost_breakdown"] = card["cost_breakdown"][:2]
        return card
