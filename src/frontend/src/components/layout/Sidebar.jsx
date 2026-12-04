import { useMemo, useState } from "react";
import { Compass, Luggage, MessageSquare, Plus, Search, Trash2, X } from "lucide-react";
import { relativeTime } from "../../utils/format";

/** Agrupa los chats por fecha como en los asistentes modernos. */
function groupByDate(chats) {
  const startOfToday = new Date().setHours(0, 0, 0, 0);
  const DAY = 86400000;
  const groups = [
    ["Hoy", []],
    ["Ayer", []],
    ["Últimos 7 días", []],
    ["Anteriores", []],
  ];
  for (const chat of chats) {
    const t = chat.updatedAt || 0;
    const index = t >= startOfToday ? 0 : t >= startOfToday - DAY ? 1 : t >= startOfToday - 7 * DAY ? 2 : 3;
    groups[index][1].push(chat);
  }
  return groups.filter(([, items]) => items.length);
}

export default function Sidebar({
  chats,
  activeChatId,
  view,
  tripsCount,
  onSelectChat,
  onNewChat,
  onDeleteChat,
  onClearHistory,
  onOpenTrips,
  isOpen,
  onClose,
}) {
  const [query, setQuery] = useState("");
  const [confirmClear, setConfirmClear] = useState(false);
  const filteredChats = useMemo(() => {
    const needle = query.trim().toLowerCase();
    const sorted = [...chats].sort((a, b) => b.updatedAt - a.updatedAt);
    if (!needle) return sorted;
    return sorted.filter(
      (chat) => chat.title.toLowerCase().includes(needle) || chat.messages.some((m) => m.text?.toLowerCase().includes(needle)),
    );
  }, [chats, query]);
  const hasHistory = chats.some((chat) => chat.messages.length > 0);

  return (
    <>
      <div
        className={`fixed inset-0 z-30 bg-pizarra-900/20 backdrop-blur-sm transition lg:hidden ${isOpen ? "opacity-100" : "pointer-events-none opacity-0"}`}
        onClick={onClose}
        aria-hidden="true"
      />
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-[18.5rem] flex-col gap-4 border-r border-pizarra-100 bg-white p-4 transition-transform duration-300 lg:static lg:z-auto lg:translate-x-0 lg:bg-cielo-50/50 ${
          isOpen ? "translate-x-0" : "-translate-x-full"
        }`}
        aria-label="Conversaciones y viajes"
      >
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-cielo-600 shadow-soft">
              <Compass className="h-5 w-5 text-white" />
            </div>
            <div>
              <p className="font-display text-lg font-semibold leading-none text-pizarra-800">ViajaIA</p>
              <p className="text-[11px] font-medium text-pizarra-500">Turismo inteligente · Colombia</p>
            </div>
          </div>
          <button type="button" className="icon-btn lg:hidden" onClick={onClose} aria-label="Cerrar panel">
            <X className="h-5 w-5" />
          </button>
        </div>

        <button type="button" onClick={onNewChat} className="btn-primary w-full py-3">
          <Plus className="h-4 w-4" /> Nuevo chat
        </button>

        <button
          type="button"
          onClick={onOpenTrips}
          className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold transition ${
            view === "trips" ? "bg-white text-cielo-700 shadow-soft ring-1 ring-cielo-100" : "text-pizarra-700 hover:bg-white/80"
          }`}
          aria-current={view === "trips" ? "page" : undefined}
        >
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-durazno-100 text-durazno-700">
            <Luggage className="h-4 w-4" />
          </span>
          Mis viajes
          {tripsCount > 0 && (
            <span className="ml-auto rounded-full bg-durazno-100 px-2 py-0.5 text-[11px] font-bold text-durazno-800">{tripsCount}</span>
          )}
        </button>

        <label className="relative block">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-pizarra-400" />
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Buscar en mis chats"
            className="field py-2 pl-9"
            aria-label="Buscar chats"
          />
        </label>

        <nav className="scroll-soft -mr-2 min-h-0 flex-1 space-y-4 overflow-y-auto pr-2" aria-label="Conversaciones">
          {filteredChats.length === 0 && <p className="px-2 py-4 text-center text-xs text-pizarra-400">Sin resultados</p>}
          {groupByDate(filteredChats).map(([label, items]) => (
            <div key={label} className="space-y-1">
              <p className="px-1 pb-1 text-[11px] font-semibold uppercase tracking-wider text-pizarra-400">{label}</p>
              {items.map((chat) => {
                const active = view === "chat" && chat.id === activeChatId;
                return (
                  <div
                    key={chat.id}
                    className={`group flex items-center gap-1 rounded-xl pl-3 pr-1.5 transition ${
                      active ? "bg-white shadow-soft ring-1 ring-cielo-100" : "hover:bg-white/80"
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => onSelectChat(chat.id)}
                      className="flex min-w-0 flex-1 items-center gap-2.5 py-2.5 text-left"
                      aria-current={active ? "true" : undefined}
                    >
                      <MessageSquare className={`h-4 w-4 flex-none ${active ? "text-cielo-600" : "text-pizarra-400"}`} />
                      <span className="min-w-0">
                        <span className="block truncate text-sm font-medium text-pizarra-800">{chat.title}</span>
                        <span className="block text-[11px] text-pizarra-400">{relativeTime(chat.updatedAt)}</span>
                      </span>
                    </button>
                    <button
                      type="button"
                      onClick={() => onDeleteChat(chat.id)}
                      className="flex-none rounded-lg p-2 text-pizarra-400 opacity-40 transition hover:bg-rose-50 hover:text-rose-600 focus:opacity-100 group-hover:opacity-100 [@media(hover:none)]:opacity-100"
                      aria-label={`Eliminar el chat "${chat.title}"`}
                      title="Eliminar este chat"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                );
              })}
            </div>
          ))}
        </nav>

        {hasHistory &&
          (confirmClear ? (
            <div className="rounded-xl bg-rose-50 p-3 text-xs text-rose-800 ring-1 ring-rose-100">
              <p className="mb-2 font-medium">¿Borrar todas las conversaciones? Tus reservas y viajes se conservan.</p>
              <div className="flex gap-2">
                <button type="button" className="btn-secondary flex-1 py-1.5 text-xs" onClick={() => setConfirmClear(false)}>
                  No
                </button>
                <button
                  type="button"
                  className="flex-1 rounded-xl bg-rose-500 py-1.5 font-semibold text-white hover:bg-rose-600"
                  onClick={() => {
                    onClearHistory();
                    setConfirmClear(false);
                  }}
                >
                  Sí, borrar
                </button>
              </div>
            </div>
          ) : (
            <button
              type="button"
              onClick={() => setConfirmClear(true)}
              className="flex items-center justify-center gap-1.5 rounded-xl px-3 py-2 text-xs font-medium text-pizarra-500 transition hover:bg-white hover:text-rose-600"
            >
              <Trash2 className="h-3.5 w-3.5" /> Limpiar historial
            </button>
          ))}
      </aside>
    </>
  );
}
