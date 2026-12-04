import { AlertTriangle, Menu, MessageCircle, PanelRightClose, Wifi, WifiOff } from "lucide-react";
import NotificationBell from "../notifications/NotificationBell";
import { useTravelStore } from "../../store/TravelStore";
import { formatCOP, initials } from "../../utils/format";

const STATUS = {
  online: { label: "IA conectada", icon: Wifi, className: "bg-menta-50 text-menta-700 ring-menta-100" },
  degraded: { label: "Modelos sin cargar", icon: AlertTriangle, className: "bg-durazno-50 text-durazno-700 ring-durazno-100" },
  offline: { label: "Backend apagado", icon: WifiOff, className: "bg-rose-50 text-rose-700 ring-rose-100" },
  checking: { label: "Conectando…", icon: Wifi, className: "bg-pizarra-50 text-pizarra-500 ring-pizarra-100" },
};

/** Lo que la IA ya entendió del viaje actual, en pastillas pequeñas. */
function ContextPills({ context }) {
  const ctx = context || {};
  const pills = [
    ctx.presupuesto_cop && formatCOP(ctx.presupuesto_cop),
    ctx.dias && `${ctx.dias} días`,
    ctx.destino || ctx.region || ctx.departamento,
    ...(ctx.estilos || []).slice(0, 2),
    ctx.acompanantes,
  ].filter(Boolean).slice(0, 5);
  if (!pills.length) return null;
  return (
    <div className="hidden flex-none gap-1.5 xl:flex" aria-label="Lo que entendí de tu viaje">
      {pills.map((p) => (
        <span key={p} className="whitespace-nowrap rounded-full bg-durazno-50 px-2.5 py-1 text-[11px] font-medium capitalize text-durazno-800 ring-1 ring-durazno-100">
          {p}
        </span>
      ))}
    </div>
  );
}

export default function Header({ title, context, status, onRefresh, onMenu, chatOpen, onToggleChat, onOpenTrips, bellOpen, onBellChange, onScheduled, onShowSummary }) {
  const { profile } = useTravelStore();
  const s = STATUS[status];
  return (
    <header className="relative z-30 flex items-center gap-3 border-b border-pizarra-100 bg-white/90 px-4 py-3 backdrop-blur sm:px-6">
      <button type="button" className="icon-btn lg:hidden" onClick={onMenu} aria-label="Abrir menú">
        <Menu className="h-5 w-5" />
      </button>
      <div className="flex min-w-0 flex-1 items-center gap-3">
        <h2 className="min-w-0 truncate font-display text-lg font-semibold text-pizarra-800">{title}</h2>
        <ContextPills context={context} />
      </div>
      <button
        type="button"
        onClick={onRefresh}
        className={`hidden items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-semibold ring-1 sm:inline-flex ${s.className}`}
        title="Verificar conexión con el backend"
      >
        <s.icon className="h-3.5 w-3.5" /> {s.label}
      </button>
      <button
        type="button"
        onClick={onToggleChat}
        aria-pressed={chatOpen}
        className={`inline-flex h-10 items-center gap-1.5 rounded-xl px-3 text-sm font-semibold ring-1 transition ${
          chatOpen ? "bg-cielo-50 text-cielo-700 ring-cielo-100 hover:bg-cielo-100" : "bg-cielo-600 text-white ring-cielo-600 shadow-soft hover:bg-cielo-700"
        }`}
        aria-label={chatOpen ? "Guardar chat" : "Abrir chat"}
        title={chatOpen ? "Guardar chat" : "Abrir chat"}
      >
        {chatOpen ? <PanelRightClose className="h-4 w-4" /> : <MessageCircle className="h-4 w-4" />}
        <span className="hidden sm:inline">{chatOpen ? "Guardar chat" : "Chat"}</span>
      </button>
      <NotificationBell open={bellOpen} onOpenChange={onBellChange} onScheduled={onScheduled} onShowSummary={onShowSummary} />
      <button
        type="button"
        onClick={onOpenTrips}
        className="flex h-10 w-10 items-center justify-center rounded-xl bg-cielo-600 text-sm font-semibold text-white shadow-soft transition hover:bg-cielo-700"
        aria-label="Abrir mi perfil y Mis viajes"
        title="Mis viajes"
      >
        {initials(profile.nombre)}
      </button>
    </header>
  );
}
