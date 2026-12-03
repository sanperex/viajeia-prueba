import { useEffect, useRef, useState } from "react";
import { Bell, CalendarPlus, ChevronRight } from "lucide-react";
import ScheduleForm from "../booking/ScheduleForm";
import { CardImage } from "../cards/RecommendationCard";
import { reservationBudget, useTravelStore } from "../../store/TravelStore";
import { formatCOP, formatDate, isoDateFromToday, nightsBetween } from "../../utils/format";

/** Aviso corto según el estado de la reserva (igual que GET /api/notificaciones). */
export function reservationHint(reservation) {
  if (!reservation.schedule) return "Agenda tus fechas y horarios";
  const days = nightsBetween(isoDateFromToday(0), reservation.schedule.check_in);
  if (reservation.schedule.check_in === isoDateFromToday(0)) return "¡Tu viaje es hoy!";
  if (days > 0 && days <= 14) return days === 1 ? "Tu viaje es mañana" : `Tu viaje es en ${days} días`;
  return days > 0 ? "Viaje agendado" : "Viaje realizado";
}

export function StatusBadge({ status }) {
  const agendado = status === "agendado";
  return (
    <span
      className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
        agendado ? "bg-menta-100 text-menta-800" : "bg-durazno-100 text-durazno-800"
      }`}
    >
      {agendado ? "Agendado" : "Reservado"}
    </span>
  );
}

/** Campana del header: muestra las reservas y permite agendar fechas/horarios. */
export default function NotificationBell({ open, onOpenChange, onScheduled, onShowSummary }) {
  const { activeReservations, scheduleReservation } = useTravelStore();
  const [editingId, setEditingId] = useState(null);
  const rootRef = useRef(null);
  const pending = activeReservations.filter((r) => r.status === "reservado");

  useEffect(() => {
    if (!open) return undefined;
    // Si solo hay una reserva por agendar, se abre su formulario directo.
    if (pending.length === 1 && !editingId) setEditingId(pending[0].id);
    const onDown = (event) => {
      // Los modales viven en un portal: un clic dentro de ellos no cierra el panel.
      if (event.target.closest?.('[role="dialog"]')) return;
      if (!rootRef.current?.contains(event.target)) onOpenChange(false);
    };
    const onKey = (event) => event.key === "Escape" && onOpenChange(false);
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDown);
      document.removeEventListener("keydown", onKey);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  useEffect(() => {
    if (!open) setEditingId(null);
  }, [open]);

  const save = (reservationId, schedule) => {
    const updated = scheduleReservation(reservationId, schedule);
    setEditingId(null);
    onOpenChange(false);
    if (updated) onScheduled(updated);
  };

  const count = activeReservations.length;
  return (
    <div ref={rootRef} className="relative">
      <button
        type="button"
        className={`icon-btn relative ${open ? "bg-cielo-50 text-cielo-700" : ""}`}
        onClick={() => onOpenChange(!open)}
        aria-expanded={open}
        aria-haspopup="dialog"
        aria-label={`Notificaciones: ${count} ${count === 1 ? "reserva activa" : "reservas activas"}`}
      >
        <Bell className="h-5 w-5" />
        {count > 0 && (
          <span className="absolute -right-0.5 -top-0.5 flex h-5 min-w-[20px] items-center justify-center rounded-full bg-durazno-400 px-1 text-[11px] font-bold text-white ring-2 ring-white">
            {count > 9 ? "9+" : count}
          </span>
        )}
      </button>

      {open && (
        <div
          role="dialog"
          aria-label="Mis reservas"
          className="fixed inset-x-3 top-16 z-40 flex max-h-[80vh] flex-col overflow-hidden rounded-2xl border border-pizarra-100 bg-white shadow-lift animate-pop sm:absolute sm:inset-x-auto sm:right-0 sm:top-12 sm:w-[24rem]"
        >
          <header className="border-b border-pizarra-100 px-5 py-4">
            <p className="font-display text-base font-semibold text-pizarra-800">Mis reservas</p>
            <p className="text-xs text-pizarra-500">
              {pending.length ? `${pending.length} por agendar` : count ? "Todo agendado" : "Aún no tienes reservas"}
            </p>
          </header>

          <div className="scroll-soft flex-1 overflow-y-auto">
            {count === 0 && (
              <div className="px-5 py-10 text-center text-sm text-pizarra-500">
                <Bell className="mx-auto mb-3 h-8 w-8 text-cielo-200" />
                Toca un hotel en el chat y elige <b>Reservar este hotel</b>. Aquí podrás agendar tus fechas.
              </div>
            )}
            <ul className="divide-y divide-pizarra-100">
              {activeReservations.map((reservation) => {
                const { hotel, schedule } = reservation;
                const editing = editingId === reservation.id;
                return (
                  <li key={reservation.id} className="px-5 py-4">
                    <div className="flex gap-3">
                      <CardImage card={hotel} className="h-14 w-16 flex-none rounded-xl" />
                      <div className="min-w-0 flex-1">
                        <div className="flex items-start justify-between gap-2">
                          <p className="truncate text-sm font-semibold text-pizarra-800">{hotel.title}</p>
                          <StatusBadge status={reservation.status} />
                        </div>
                        <p className="truncate text-xs text-pizarra-500">{hotel.subtitle}</p>
                        <p className="mt-1 text-xs text-pizarra-600">
                          {schedule
                            ? `${formatDate(schedule.check_in)} → ${formatDate(schedule.check_out)}`
                            : `${formatCOP(hotel.price_per_night_cop)} / noche`}
                        </p>
                        <p className="mt-0.5 text-xs font-medium text-cielo-700">{reservationHint(reservation)}</p>
                      </div>
                    </div>

                    {editing ? (
                      <div className="mt-4">
                        <ScheduleForm reservation={reservation} onSave={(s) => save(reservation.id, s)} onCancel={() => setEditingId(null)} />
                      </div>
                    ) : (
                      <div className="mt-3 flex gap-2">
                        <button type="button" className="btn-secondary flex-1 py-2 text-xs" onClick={() => setEditingId(reservation.id)}>
                          <CalendarPlus className="h-4 w-4" /> {schedule ? "Cambiar fechas" : "Agendar fechas"}
                        </button>
                        {schedule && (
                          <button
                            type="button"
                            className="btn-secondary flex-1 py-2 text-xs"
                            onClick={() => {
                              onOpenChange(false);
                              onShowSummary(reservation);
                            }}
                          >
                            Ver resumen · {formatCOP(reservationBudget(reservation).total)} <ChevronRight className="h-4 w-4" />
                          </button>
                        )}
                      </div>
                    )}
                  </li>
                );
              })}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}
