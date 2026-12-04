import { useState } from "react";
import { CalendarClock, CalendarPlus, Check, CheckSquare, Heart, Luggage, MapPin, MessageSquare, Pencil, Sparkles, Trash2, Wallet } from "lucide-react";
import ScheduleForm from "../booking/ScheduleForm";
import { CardImage, Rating } from "../cards/RecommendationCard";
import { StatusBadge, reservationHint } from "../notifications/NotificationBell";
import { reservationBudget, useTravelStore } from "../../store/TravelStore";
import { formatCOP, formatDate, isoDateFromToday, initials } from "../../utils/format";

// Deben coincidir con el léxico del NLP y con `Preferences` del backend.
const STYLES = ["playa", "montaña", "naturaleza", "cultura", "gastronomía", "aventura", "descanso", "frío"];
const CLIMATES = [["", "Me da igual"], ["cálido", "Cálido"], ["templado", "Templado"], ["frío", "Frío"]];
const COMPANIONS = [["", "Sin definir"], ["solo", "Solo/a"], ["pareja", "En pareja"], ["familia", "En familia"], ["amigos", "Con amigos"]];
const BUDGETS = [500000, 1000000, 2000000, 4000000];

function Section({ title, icon: Icon, children, aside, id }) {
  return (
    <section id={id} className="surface scroll-mt-4 p-6">
      <div className="mb-5 flex items-center justify-between gap-3">
        <h2 className="flex items-center gap-2 font-display text-lg font-semibold text-pizarra-800">
          <Icon className="h-5 w-5 text-cielo-500" /> {title}
        </h2>
        {aside}
      </div>
      {children}
    </section>
  );
}

function Toggle({ active, onClick, children }) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      className={`rounded-full px-3.5 py-2 text-sm font-medium transition first-letter:uppercase ${
        active ? "bg-cielo-600 text-white shadow-soft" : "bg-cielo-50 text-cielo-800 ring-1 ring-cielo-100 hover:bg-cielo-100"
      }`}
    >
      {children}
    </button>
  );
}

function ProfileHeader({ stats }) {
  const { profile, updateProfile, syncState } = useTravelStore();
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(profile.nombre);
  const p = profile.preferencias;
  const prefs = [
    p.presupuesto_cop && `${formatCOP(p.presupuesto_cop)} habitual`,
    p.clima && `Clima ${p.clima}`,
    ...(p.estilos || []),
    COMPANIONS.find(([v]) => v && v === p.acompanantes)?.[1],
  ].filter(Boolean);

  const save = (event) => {
    event.preventDefault();
    updateProfile({ nombre: name.trim() || "Viajero" });
    setEditing(false);
  };

  return (
    <section className="overflow-hidden rounded-3xl border border-pizarra-100 bg-gradient-to-br from-cielo-50 via-white to-durazno-50 p-6 shadow-soft sm:p-8">
      <div className="flex flex-col gap-5 sm:flex-row sm:items-center">
        <div className="flex h-16 w-16 flex-none items-center justify-center rounded-2xl bg-cielo-600 font-display text-2xl font-semibold text-white shadow-soft">
          {initials(profile.nombre)}
        </div>
        <div className="min-w-0 flex-1">
          {editing ? (
            <form onSubmit={save} className="flex max-w-sm gap-2">
              <input className="field" value={name} onChange={(e) => setName(e.target.value)} maxLength={40} autoFocus aria-label="Tu nombre" />
              <button type="submit" className="btn-primary px-3" aria-label="Guardar nombre"><Check className="h-4 w-4" /></button>
            </form>
          ) : (
            <h1 className="flex items-center gap-2 font-display text-2xl font-semibold text-pizarra-800 sm:text-3xl">
              {profile.nombre}
              <button type="button" className="icon-btn h-8 w-8" onClick={() => { setName(profile.nombre); setEditing(true); }} aria-label="Editar nombre">
                <Pencil className="h-4 w-4" />
              </button>
            </h1>
          )}
          <div className="mt-3 flex flex-wrap gap-2">
            {prefs.length ? prefs.map((x) => <span key={x} className="tag">{x}</span>) : (
              <span className="text-sm text-pizarra-500">Configura tus preferencias abajo para que la IA te conozca.</span>
            )}
          </div>
        </div>
        <span className={`self-start rounded-full px-2.5 py-1 text-[11px] font-semibold ring-1 ${syncState === "local" ? "bg-durazno-50 text-durazno-700 ring-durazno-100" : "bg-menta-50 text-menta-700 ring-menta-100"}`}>
          {syncState === "local" ? "Guardado en este navegador" : "Guardado en el servidor"}
        </span>
      </div>
      <dl className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {stats.map(([label, value]) => (
          <div key={label} className="rounded-2xl bg-white/80 px-4 py-3 ring-1 ring-pizarra-100">
            <dt className="text-xs text-pizarra-500">{label}</dt>
            <dd className="font-display text-xl font-semibold tabular-nums text-pizarra-800 sm:text-2xl">{value}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

function Checklist({ reservation }) {
  const { updateChecklist } = useTravelStore();
  const items = reservation.checklist || [];
  const done = items.filter((i) => i.done).length;
  const toggle = (id) => updateChecklist(reservation.id, items.map((i) => (i.id === id ? { ...i, done: !i.done } : i)));
  return (
    <div className="mt-4 rounded-xl bg-menta-50/60 p-4 ring-1 ring-menta-100">
      <p className="mb-3 flex items-center justify-between text-sm font-semibold text-pizarra-700">
        <span className="flex items-center gap-2"><CheckSquare className="h-4 w-4 text-menta-600" /> Checklist del viaje</span>
        <span className="text-xs font-medium text-pizarra-500">{done}/{items.length}</span>
      </p>
      <ul className="grid gap-2 sm:grid-cols-2">
        {items.map((item) => (
          <li key={item.id}>
            <label className="flex cursor-pointer items-center gap-2.5 text-sm text-pizarra-700">
              <input type="checkbox" checked={item.done} onChange={() => toggle(item.id)} className="h-4 w-4 rounded border-pizarra-300 accent-menta-600" />
              <span className={item.done ? "text-pizarra-400 line-through" : ""}>{item.text}</span>
            </label>
          </li>
        ))}
      </ul>
    </div>
  );
}

function TripItem({ reservation, chatExists, onShowSummary, onResumeChat }) {
  const { scheduleReservation, cancelReservation } = useTravelStore();
  const [mode, setMode] = useState(null); // null | "agenda" | "cancelar" | "checklist"
  const { hotel, schedule } = reservation;
  const { nights, total } = reservationBudget(reservation);

  return (
    <li className="rounded-2xl border border-pizarra-100 p-4">
      <div className="flex flex-col gap-4 sm:flex-row">
        <CardImage card={hotel} className="aspect-video w-full flex-none rounded-xl sm:h-24 sm:w-36" />
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="font-semibold text-pizarra-800">{hotel.title}</h3>
            <StatusBadge status={reservation.status} />
          </div>
          <p className="mt-0.5 flex items-center gap-1 text-sm text-pizarra-500"><MapPin className="h-3.5 w-3.5" /> {hotel.subtitle}</p>
          <p className="mt-2 text-sm text-pizarra-600">
            {schedule ? `${formatDate(schedule.check_in)} → ${formatDate(schedule.check_out)} · ${nights} noches` : "Fechas por agendar"}
          </p>
          <p className="text-sm font-semibold tabular-nums text-pizarra-800">
            {formatCOP(total)} <span className="font-normal text-pizarra-500">presupuesto estimado · {reservationHint(reservation)}</span>
          </p>
        </div>
        <div className="flex flex-row flex-wrap gap-2 sm:w-36 sm:flex-col">
          {schedule && (
            <button type="button" className="btn-primary flex-1 py-2 text-xs" onClick={() => onShowSummary(reservation)}>Ver detalle</button>
          )}
          <button type="button" className="btn-secondary flex-1 py-2 text-xs" onClick={() => setMode(mode === "agenda" ? null : "agenda")}>
            <CalendarPlus className="h-4 w-4" /> {schedule ? "Cambiar" : "Agendar"}
          </button>
          {chatExists && (
            <button type="button" className="btn-secondary flex-1 py-2 text-xs" onClick={() => onResumeChat(reservation.chat_id)}>
              <MessageSquare className="h-4 w-4" /> Retomar chat
            </button>
          )}
        </div>
      </div>

      <div className="mt-3 flex flex-wrap gap-4 border-t border-pizarra-100 pt-3 text-xs font-semibold">
        <button type="button" className="text-cielo-700 hover:text-cielo-800" onClick={() => setMode(mode === "checklist" ? null : "checklist")}>
          {mode === "checklist" ? "Ocultar checklist" : `Checklist (${reservation.checklist.filter((i) => i.done).length}/${reservation.checklist.length})`}
        </button>
        <button type="button" className="ml-auto inline-flex items-center gap-1 text-pizarra-400 hover:text-rose-600" onClick={() => setMode("cancelar")}>
          <Trash2 className="h-3.5 w-3.5" /> Cancelar reserva
        </button>
      </div>

      {mode === "checklist" && <Checklist reservation={reservation} />}
      {mode === "agenda" && (
        <div className="mt-4 border-t border-pizarra-100 pt-4">
          <ScheduleForm
            reservation={reservation}
            onCancel={() => setMode(null)}
            onSave={(s) => {
              const updated = scheduleReservation(reservation.id, s);
              setMode(null);
              if (updated) onShowSummary(updated, true);
            }}
          />
        </div>
      )}
      {mode === "cancelar" && (
        <div className="mt-4 flex flex-wrap items-center gap-3 rounded-xl bg-rose-50 p-3 text-sm text-rose-800">
          <span className="flex-1">¿Cancelar esta reserva? Se quitará de Mis viajes.</span>
          <button type="button" className="btn-secondary py-1.5 text-xs" onClick={() => setMode(null)}>No</button>
          <button type="button" className="rounded-xl bg-rose-500 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-600" onClick={() => cancelReservation(reservation.id)}>
            Sí, cancelar
          </button>
        </div>
      )}
    </li>
  );
}

function Preferences() {
  const { profile, updateProfile } = useTravelStore();
  const p = profile.preferencias;
  const setPref = (patch) => updateProfile({ preferencias: patch });
  const toggleStyle = (style) => setPref({ estilos: p.estilos.includes(style) ? p.estilos.filter((s) => s !== style) : [...p.estilos, style] });

  return (
    <div className="space-y-6">
      <div>
        <p className="label">Presupuesto habitual por viaje (COP)</p>
        <div className="flex flex-wrap gap-2">
          {BUDGETS.map((b) => (
            <Toggle key={b} active={p.presupuesto_cop === b} onClick={() => setPref({ presupuesto_cop: p.presupuesto_cop === b ? null : b })}>
              {formatCOP(b)}
            </Toggle>
          ))}
          <input
            type="number"
            min={50000}
            step={50000}
            className="field w-40"
            placeholder="Otro monto"
            value={p.presupuesto_cop && !BUDGETS.includes(p.presupuesto_cop) ? p.presupuesto_cop : ""}
            onChange={(e) => setPref({ presupuesto_cop: e.target.value ? Number(e.target.value) : null })}
            aria-label="Otro presupuesto"
          />
        </div>
      </div>
      <div>
        <p className="label">Clima favorito</p>
        <div className="flex flex-wrap gap-2">
          {CLIMATES.map(([value, label]) => (
            <Toggle key={label} active={p.clima === value} onClick={() => setPref({ clima: value })}>{label}</Toggle>
          ))}
        </div>
      </div>
      <div>
        <p className="label">Estilos de viaje</p>
        <div className="flex flex-wrap gap-2">
          {STYLES.map((style) => (
            <Toggle key={style} active={p.estilos.includes(style)} onClick={() => toggleStyle(style)}>{style}</Toggle>
          ))}
        </div>
      </div>
      <div>
        <p className="label">Normalmente viajo</p>
        <div className="flex flex-wrap gap-2">
          {COMPANIONS.map(([value, label]) => (
            <Toggle key={label} active={p.acompanantes === value} onClick={() => setPref({ acompanantes: value })}>{label}</Toggle>
          ))}
        </div>
      </div>
      <p className="flex items-start gap-2 rounded-xl bg-menta-50 p-3 text-sm text-menta-900">
        <Sparkles className="mt-0.5 h-4 w-4 flex-none" />
        Se guardan solas en tu perfil. La IA las usa en todos tus chats; lo que digas en la conversación tiene prioridad.
      </p>
    </div>
  );
}

/** Próximo viaje y presupuesto total en una franja. */
function TripsSummary({ reservations }) {
  const today = isoDateFromToday(0);
  const next = reservations
    .filter((r) => r.schedule && r.schedule.check_in >= today)
    .sort((a, b) => a.schedule.check_in.localeCompare(b.schedule.check_in))[0];
  const total = reservations.reduce((sum, r) => sum + reservationBudget(r).total, 0);
  return (
    <div className="mb-5 grid gap-3 sm:grid-cols-2">
      <div className="flex items-center gap-3 rounded-2xl bg-cielo-50 p-4">
        <CalendarClock className="h-5 w-5 flex-none text-cielo-600" />
        <p className="text-sm text-pizarra-700">
          {next ? <>Próximo viaje: <b>{next.hotel.title}</b> · {formatDate(next.schedule.check_in)}</> : "Sin viajes próximos agendados"}
        </p>
      </div>
      <div className="flex items-center gap-3 rounded-2xl bg-durazno-50 p-4">
        <Wallet className="h-5 w-5 flex-none text-durazno-600" />
        <p className="text-sm text-pizarra-700">Hospedaje estimado en total: <b className="tabular-nums">{formatCOP(total)}</b></p>
      </div>
    </div>
  );
}

/** Vista de usuario: perfil, historial de viajes, favoritos y preferencias. */
export default function ProfileView({ chats, onShowSummary, onAsk, onResumeChat }) {
  const { reservations, favorites, toggleFavorite } = useTravelStore();
  const scheduled = reservations.filter((r) => r.status === "agendado").length;
  const chatIds = new Set(chats.filter((c) => c.messages.length).map((c) => c.id));
  const stats = [["Reservas", reservations.length], ["Agendados", scheduled], ["Favoritos", favorites.length], ["Chats", chatIds.size]];

  return (
    <div className="mx-auto max-w-5xl space-y-6 py-6">
      <ProfileHeader stats={stats} />

      <Section title="Historial de viajes y reservas" icon={Luggage}>
        {reservations.length === 0 ? (
          <p className="rounded-2xl bg-cielo-50 p-6 text-center text-sm text-pizarra-600">
            Aún no tienes reservas. Pide “Hoteles en Cartagena” en el chat y reserva el que te guste.
          </p>
        ) : (
          <>
            <TripsSummary reservations={reservations} />
            <ul className="space-y-4">
              {reservations.map((r) => (
                <TripItem key={r.id} reservation={r} chatExists={chatIds.has(r.chat_id)} onShowSummary={onShowSummary} onResumeChat={onResumeChat} />
              ))}
            </ul>
          </>
        )}
      </Section>

      <Section title="Destinos guardados" icon={Heart}>
        {favorites.length === 0 ? (
          <p className="rounded-2xl bg-cielo-50 p-6 text-center text-sm text-pizarra-600">
            Toca el corazón de un destino en el chat para guardarlo aquí.
          </p>
        ) : (
          <ul className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {favorites.map(({ key, card }) => (
              <li key={key} className="overflow-hidden rounded-2xl border border-pizarra-100">
                <CardImage card={card} className="aspect-video w-full" />
                <div className="space-y-3 p-5">
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <p className="truncate font-semibold text-pizarra-800">{card.title}</p>
                      <p className="truncate text-sm text-pizarra-500">{card.subtitle}</p>
                    </div>
                    <Rating value={card.rating} />
                  </div>
                  <div className="flex gap-2">
                    <button type="button" className="btn-primary flex-1 py-2 text-xs" onClick={() => onAsk(`Quiero ir ${card.days || 3} días a ${card.title}, ¿cuánto presupuesto necesito?`)}>
                      Planear viaje
                    </button>
                    <button type="button" className="btn-secondary px-3 py-2" onClick={() => toggleFavorite(card)} aria-label={`Quitar ${card.title} de favoritos`}>
                      <Heart className="h-4 w-4 fill-rose-400 text-rose-400" />
                    </button>
                  </div>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Section>

      <Section id="preferencias" title="Preferencias de viaje" icon={Sparkles}>
        <Preferences />
      </Section>
    </div>
  );
}
