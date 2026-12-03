import { CalendarCheck2, Clock, MapPin, PartyPopper, Users, Wallet } from "lucide-react";
import Modal from "../ui/Modal";
import { CardImage, Rating } from "../cards/RecommendationCard";
import { reservationBudget } from "../../store/TravelStore";
import { formatCOP, formatDate } from "../../utils/format";

function Row({ icon: Icon, label, children }) {
  return (
    <div className="flex items-start gap-3 py-3">
      <span className="flex h-9 w-9 flex-none items-center justify-center rounded-xl bg-cielo-50 text-cielo-600">
        <Icon className="h-4 w-4" />
      </span>
      <div className="min-w-0">
        <p className="text-xs font-semibold text-pizarra-500">{label}</p>
        <p className="text-sm font-medium text-pizarra-800">{children}</p>
      </div>
    </div>
  );
}

/** Confirmación final con el resumen completo del viaje agendado. */
export default function TripSummaryModal({ reservation, justScheduled = false, onClose, onGoToTrips }) {
  if (!reservation?.schedule) return null;
  const { hotel, schedule } = reservation;
  const { nights, rooms, total } = reservationBudget(reservation);

  return (
    <Modal
      open
      onClose={onClose}
      title={justScheduled ? "¡Viaje agendado!" : "Resumen del viaje"}
      footer={
        <>
          <button type="button" className="btn-secondary" onClick={onClose}>Seguir explorando</button>
          {onGoToTrips && (
            <button type="button" className="btn-primary" onClick={onGoToTrips}>Ver Mis viajes</button>
          )}
        </>
      }
    >
      {justScheduled && (
        <div className="flex items-center gap-3 bg-menta-50 px-6 py-4 text-sm text-menta-900">
          <PartyPopper className="h-5 w-5 flex-none text-menta-600" />
          Tu viaje quedó guardado en tu historial. ¡Buen viaje por Colombia!
        </div>
      )}
      <div className="p-6">
        <div className="flex gap-4">
          <CardImage card={hotel} className="h-20 w-28 flex-none rounded-xl" />
          <div className="min-w-0">
            <h3 className="font-display text-lg font-semibold leading-snug text-pizarra-800">{hotel.title}</h3>
            <p className="mt-0.5 flex items-center gap-1 truncate text-sm text-pizarra-500">
              <MapPin className="h-3.5 w-3.5" /> {hotel.subtitle}
            </p>
            <Rating value={hotel.rating} className="mt-2" />
          </div>
        </div>

        <div className="mt-4 divide-y divide-pizarra-100">
          <Row icon={CalendarCheck2} label="Fechas">
            {formatDate(schedule.check_in)} → {formatDate(schedule.check_out)} · {nights} {nights === 1 ? "noche" : "noches"}
          </Row>
          <Row icon={Clock} label="Horarios">
            Llegada {schedule.hora_llegada} · Salida {schedule.hora_salida}
          </Row>
          <Row icon={Users} label="Huéspedes">
            {schedule.huespedes} {schedule.huespedes === 1 ? "persona" : "personas"} · {rooms} {rooms === 1 ? "habitación" : "habitaciones"}
          </Row>
          <Row icon={Wallet} label="Presupuesto estimado de hospedaje">
            <span className="text-base font-bold tabular-nums">{formatCOP(total)}</span>
            <span className="text-pizarra-500"> ({formatCOP(hotel.price_per_night_cop)} / noche)</span>
          </Row>
        </div>
        <p className="mt-2 text-xs text-pizarra-400">Precios de referencia en COP. Reserva de demostración, sin cobro.</p>
      </div>
    </Modal>
  );
}
