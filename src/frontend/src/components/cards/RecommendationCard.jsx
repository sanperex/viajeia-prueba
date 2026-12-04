import { useState } from "react";
import { ArrowRight, BedDouble, CheckCircle2, Compass, Heart, MapPin, Star } from "lucide-react";
import { useTravelStore } from "../../store/TravelStore";
import { formatCOP } from "../../utils/format";

/** Etiquetas cortas y útiles: primero las que salen de las métricas, luego las del dataset. */
export function cardTags(card, max = 3) {
  const tags = (card.tags || []).map((t) => t.toLowerCase());
  const has = (...words) => words.some((w) => tags.includes(w));
  const derived = [];
  const m = card.metrics || {};
  if (card.type === "hotel") {
    if (has("desayuno incluido")) derived.push("Desayuno incluido");
    if (has("céntrico") || m["ubicación"] >= 9) derived.push("Cerca del centro");
    if (has("romántico")) derived.push("Ideal pareja");
    if (has("familiar", "familia")) derived.push("Ideal familia");
    if (m["limpieza"] >= 9) derived.push("Muy limpio");
    if (m["calidad-precio"] >= 9 || has("económico")) derived.push("Buen precio");
  } else {
    if (card.clima) derived.push(`Clima ${card.clima}`);
    if (has("romántico")) derived.push("Ideal pareja");
  }
  const skip = new Set(["desayuno incluido", "céntrico", "romántico", "familiar", "familia", "económico"]);
  return [...new Set([...derived, ...(card.tags || []).filter((t) => !skip.has(t.toLowerCase()))])].slice(0, max);
}

export function Rating({ value, className = "" }) {
  if (value === null || value === undefined) return null;
  return (
    <span className={`inline-flex items-center gap-1 rounded-full bg-durazno-50 px-2 py-1 text-xs font-semibold text-pizarra-700 ring-1 ring-durazno-100 ${className}`}>
      <Star className="h-3.5 w-3.5 fill-durazno-400 text-durazno-400" aria-hidden="true" />
      {Number(value).toFixed(1)}
      <span className="sr-only">de 5</span>
    </span>
  );
}

export function CardImage({ card, className = "" }) {
  const [failed, setFailed] = useState(false);
  const Icon = card.type === "hotel" ? BedDouble : Compass;
  return failed || !card.image_url ? (
    <div className={`flex items-center justify-center bg-gradient-to-br from-cielo-100 via-menta-50 to-durazno-50 ${className}`}>
      <Icon className="h-10 w-10 text-cielo-400" aria-hidden="true" />
    </div>
  ) : (
    <img src={card.image_url} alt={card.title} loading="lazy" onError={() => setFailed(true)} className={`object-cover ${className}`} />
  );
}

/** Precio principal: por noche (hotel) o total del viaje (destino). */
export function PriceBadge({ card }) {
  const isHotel = card.type === "hotel";
  const amount = isHotel ? card.price_per_night_cop ?? card.estimated_cost_cop : card.estimated_cost_cop;
  const unit = isHotel ? "/ noche" : card.days ? `· ${card.days} días` : "";
  return (
    <div className="inline-flex items-baseline gap-1.5 rounded-xl bg-durazno-50 px-3 py-2 ring-1 ring-durazno-100">
      <span className="text-base font-bold tabular-nums text-pizarra-800">{formatCOP(amount)}</span>
      <span className="text-xs font-medium text-pizarra-500">{unit}</span>
    </div>
  );
}

export default function RecommendationCard({ card, index = 0, onOpen }) {
  const { reservationForHotel, isFavorite, toggleFavorite } = useTravelStore();
  const isHotel = card.type === "hotel";
  const reserved = isHotel && reservationForHotel(card.id);
  const favorite = !isHotel && isFavorite(card);

  const open = () => onOpen?.(card);
  return (
    <article
      role="button"
      tabIndex={0}
      onClick={open}
      onKeyDown={(event) => (event.key === "Enter" || event.key === " ") && (event.preventDefault(), open())}
      aria-label={`${card.title}, ${card.subtitle}. Ver detalle`}
      className="group flex cursor-pointer flex-col overflow-hidden rounded-2xl border border-pizarra-100 bg-white shadow-soft transition duration-200 hover:-translate-y-0.5 hover:border-cielo-200 hover:shadow-lift animate-fade-up"
      style={{ animationDelay: `${index * 60}ms` }}
    >
      <div className="relative aspect-video overflow-hidden bg-cielo-50">
        <CardImage card={card} className="h-full w-full transition duration-500 group-hover:scale-[1.03]" />
        <div className="pointer-events-none absolute inset-x-0 bottom-0 h-1/2 bg-gradient-to-t from-pizarra-900/50 to-transparent" />
        {Number.isFinite(card.ml_score) && card.ml_score > 0 && (
          <span
            className="absolute bottom-3 left-3 inline-flex items-center gap-1 rounded-full bg-white/95 px-2.5 py-1 text-[11px] font-semibold text-cielo-700 shadow-sm"
            title="Qué tanto encaja con lo que buscas, según el modelo"
          >
            <span className="h-1.5 w-1.5 rounded-full bg-menta-500" aria-hidden="true" /> {Math.round(card.ml_score)}% para ti
          </span>
        )}
        <span className="absolute left-3 top-3 rounded-full bg-white/90 px-2.5 py-1 text-[11px] font-semibold text-pizarra-700 shadow-sm backdrop-blur">
          {isHotel ? "Hotel" : "Destino"}
        </span>
        {reserved && (
          <span className="absolute right-3 top-3 inline-flex items-center gap-1 rounded-full bg-menta-100 px-2.5 py-1 text-[11px] font-semibold text-menta-800 shadow-sm">
            <CheckCircle2 className="h-3.5 w-3.5" /> Reservado
          </span>
        )}
        {!isHotel && (
          <button
            type="button"
            onClick={(event) => {
              event.stopPropagation();
              toggleFavorite(card);
            }}
            className="absolute right-3 top-3 inline-flex h-9 w-9 items-center justify-center rounded-full bg-white/90 text-pizarra-500 shadow-sm backdrop-blur transition hover:text-rose-500"
            aria-pressed={favorite}
            aria-label={favorite ? `Quitar ${card.title} de favoritos` : `Guardar ${card.title} en favoritos`}
          >
            <Heart className={`h-4 w-4 ${favorite ? "fill-rose-400 text-rose-400" : ""}`} />
          </button>
        )}
      </div>

      <div className="flex flex-1 flex-col gap-4 p-5">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <h3 className="line-clamp-2 font-display text-lg font-semibold leading-snug text-pizarra-800">{card.title}</h3>
            <p className="mt-1 flex items-center gap-1 truncate text-sm text-pizarra-500">
              <MapPin className="h-3.5 w-3.5 flex-none" aria-hidden="true" /> {card.subtitle}
            </p>
          </div>
          <Rating value={card.rating} className="flex-none" />
        </div>

        <PriceBadge card={card} />

        <ul className="flex flex-wrap gap-2" aria-label="Etiquetas">
          {cardTags(card).map((tag) => (
            <li key={tag} className="tag">{tag}</li>
          ))}
        </ul>

        <p className="mt-auto inline-flex items-center gap-1 text-sm font-semibold text-cielo-700 group-hover:text-cielo-800">
          {isHotel ? (reserved ? "Ver mi reserva" : "Ver detalle y reservar") : "Ver detalle"}
          <ArrowRight className="h-4 w-4 transition group-hover:translate-x-0.5" />
        </p>
      </div>
    </article>
  );
}
