import { Bell, CheckCircle2, MapPin, Quote } from "lucide-react";
import Modal from "../ui/Modal";
import { CardImage, PriceBadge, Rating, cardTags } from "../cards/RecommendationCard";
import { useTravelStore } from "../../store/TravelStore";
import { formatCOP } from "../../utils/format";

const ASPECTS = [
  ["ubicación", "Ubicación"],
  ["servicio", "Servicio"],
  ["limpieza", "Limpieza"],
  ["calidad-precio", "Calidad-precio"],
];

function AspectBar({ label, value }) {
  return (
    <div>
      <div className="mb-1 flex justify-between text-xs text-pizarra-600">
        <span>{label}</span>
        <span className="font-semibold tabular-nums">{value.toFixed(1)}/10</span>
      </div>
      <div className="h-1.5 overflow-hidden rounded-full bg-cielo-50">
        <div className="h-full rounded-full bg-cielo-400" style={{ width: `${value * 10}%` }} />
      </div>
    </div>
  );
}

/** Detalle del hotel con el flujo de reserva (sin duplicados). */
export default function HotelDetailModal({ card, chatId, onClose, onOpenNotifications }) {
  const { reservationForHotel, reserveHotel } = useTravelStore();
  if (!card) return null;
  const reserved = Boolean(reservationForHotel(card.id));
  const metrics = card.metrics || {};

  return (
    <Modal
      open
      onClose={onClose}
      title="Detalle del hotel"
      footer={
        <>
          <button type="button" className="btn-secondary" onClick={onClose}>
            {reserved ? "Volver" : "Cancelar / Volver"}
          </button>
          {reserved ? (
            <button type="button" className="btn-confirmed" disabled aria-live="polite">
              <CheckCircle2 className="h-4 w-4" /> Tu reservación ha sido reservada
            </button>
          ) : (
            <button type="button" className="btn-primary" onClick={() => reserveHotel(card, chatId)}>
              Reservar este hotel
            </button>
          )}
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

        <div className="flex flex-wrap items-center gap-3">
          <PriceBadge card={card} />
          {card.nights && (
            <span className="text-sm text-pizarra-500">
              {card.nights} {card.nights === 1 ? "noche" : "noches"} ≈ <b className="text-pizarra-700">{formatCOP(card.estimated_cost_cop)}</b>
            </span>
          )}
        </div>

        <ul className="flex flex-wrap gap-2">
          {cardTags(card, 4).map((tag) => (
            <li key={tag} className="tag">{tag}</li>
          ))}
        </ul>

        {reserved && (
          <div className="flex gap-3 rounded-2xl bg-menta-50 p-4 text-sm text-menta-900 ring-1 ring-menta-100">
            <Bell className="mt-0.5 h-4 w-4 flex-none" />
            <p>
              Listo. Agenda tus fechas y horarios desde la campanita de arriba.{" "}
              <button type="button" className="font-semibold underline underline-offset-2" onClick={onOpenNotifications}>
                Agendar ahora
              </button>
            </p>
          </div>
        )}

        {ASPECTS.some(([key]) => metrics[key] !== undefined) && (
          <section className="grid gap-3 sm:grid-cols-2">
            {ASPECTS.filter(([key]) => metrics[key] !== undefined).map(([key, label]) => (
              <AspectBar key={key} label={label} value={Number(metrics[key])} />
            ))}
          </section>
        )}

        {card.highlight_review && (
          <blockquote className="flex gap-3 rounded-2xl bg-cielo-50 p-4 text-sm italic text-pizarra-700">
            <Quote className="h-4 w-4 flex-none text-cielo-400" /> {card.highlight_review}
          </blockquote>
        )}

        <p className="text-sm leading-relaxed text-pizarra-600">{card.justification}</p>
      </div>
    </Modal>
  );
}
