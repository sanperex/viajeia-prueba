import { CalendarDays, Heart, MapPin } from "lucide-react";
import Modal from "../ui/Modal";
import { CardImage, PriceBadge, Rating, cardTags } from "../cards/RecommendationCard";
import { useTravelStore } from "../../store/TravelStore";
import { formatCOP } from "../../utils/format";

/** Detalle de un destino: costos, imperdibles y atajos al chat. */
export default function DestinationDetailModal({ card, onClose, onAsk }) {
  const { isFavorite, toggleFavorite } = useTravelStore();
  if (!card) return null;
  const favorite = isFavorite(card);
  const ask = (text) => {
    onClose();
    onAsk(text);
  };

  return (
    <Modal
      open
      onClose={onClose}
      title="Detalle del destino"
      footer={
        <>
          <button type="button" className="btn-secondary" onClick={() => toggleFavorite(card)} aria-pressed={favorite}>
            <Heart className={`h-4 w-4 ${favorite ? "fill-rose-400 text-rose-400" : ""}`} />
            {favorite ? "Guardado" : "Guardar en favoritos"}
          </button>
          <button type="button" className="btn-primary" onClick={() => ask(`Hoteles en ${card.title}`)}>
            Ver hoteles aquí
          </button>
        </>
      }
    >
      <CardImage card={card} className="aspect-video w-full" />
      <div className="space-y-6 p-6">
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0">
            <h3 className="font-display text-2xl font-semibold leading-tight text-pizarra-800">{card.title}</h3>
            <p className="mt-1 flex items-center gap-1 text-sm text-pizarra-500">
              <MapPin className="h-4 w-4" /> {card.subtitle}
            </p>
          </div>
          <Rating value={card.rating} />
        </div>

        <PriceBadge card={card} />

        {card.cost_breakdown?.length > 0 && (
          <dl className="divide-y divide-pizarra-100 rounded-2xl bg-durazno-50/60 px-4 ring-1 ring-durazno-100">
            {card.cost_breakdown.map((item) => (
              <div key={item.label} className="flex justify-between py-2.5 text-sm">
                <dt className="text-pizarra-600">{item.label}</dt>
                <dd className="font-semibold tabular-nums text-pizarra-800">{formatCOP(item.value_cop)}</dd>
              </div>
            ))}
          </dl>
        )}

        <ul className="flex flex-wrap gap-2">
          {cardTags(card, 5).map((tag) => (
            <li key={tag} className="tag">{tag}</li>
          ))}
        </ul>

        {card.actividades?.length > 0 && (
          <section>
            <h4 className="mb-2 text-sm font-semibold text-pizarra-700">Imperdibles</h4>
            <ul className="space-y-1.5 text-sm text-pizarra-600">
              {card.actividades.map((activity) => (
                <li key={activity} className="flex gap-2">
                  <span className="mt-2 h-1.5 w-1.5 flex-none rounded-full bg-durazno-400" /> {activity}
                </li>
              ))}
            </ul>
          </section>
        )}

        {card.mejor_temporada && (
          <p className="flex items-center gap-2 text-sm text-pizarra-600">
            <CalendarDays className="h-4 w-4 text-cielo-500" /> Mejor temporada: {card.mejor_temporada}
          </p>
        )}

        <p className="text-sm leading-relaxed text-pizarra-600">{card.justification}</p>

        <div className="flex flex-wrap gap-2">
          <button type="button" className="chip text-xs" onClick={() => ask(`¿Qué hacer en ${card.title}?`)}>
            ¿Qué hacer allí?
          </button>
          <button
            type="button"
            className="chip text-xs"
            onClick={() => ask(`Quiero ir ${card.days || 3} días a ${card.title}, ¿cuánto presupuesto necesito?`)}
          >
            ¿Cuánto necesito?
          </button>
        </div>
      </div>
    </Modal>
  );
}
