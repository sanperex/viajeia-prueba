// Estado global del viajero: chats, reservas, favoritos y perfil.
// Funciona "offline first": cada cambio se aplica al instante en LocalStorage y se envía al backend.
// Si el backend está apagado, la operación queda en una cola (outbox) y se reenvía al reconectar;
// después el backend pasa a ser la fuente de verdad.
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import usePersistentState from "../hooks/usePersistentState";
import * as api from "../services/travelApi";
import { createId, loadJSON, nightsBetween, saveJSON } from "../utils/format";

const KEYS = {
  chats: "viajaia.chats.v2",
  reservations: "viajaia.reservas.v1",
  favorites: "viajaia.favoritos.v1",
  profile: "viajaia.perfil.v1",
  outbox: "viajaia.outbox.v1",
  migrated: "viajaia.migrado.v2",
};

export const NEW_CHAT_TITLE = "Nuevo viaje";
export const DEFAULT_PROFILE = { nombre: "Viajero", preferencias: { presupuesto_cop: null, clima: "", estilos: [], acompanantes: "" } };
const BASE_CHECKLIST = ["Documento de identidad", "Confirmar transporte al destino", "Efectivo y tarjetas", "Cargador y batería externa", "Seguro o carné de salud"];

export function createChat() {
  return { id: createId(), title: NEW_CHAT_TITLE, messages: [], context: {}, updatedAt: Date.now() };
}

// ---------------- Normalización (datos viejos de LocalStorage o del backend) ----------------
function normalizeProfile(p) {
  if (!p) return DEFAULT_PROFILE;
  if ("name" in p) {
    return { nombre: p.name, preferencias: { presupuesto_cop: p.budget ?? null, clima: p.climate || "", estilos: p.styles || [], acompanantes: p.companions || "" } };
  }
  return { nombre: p.nombre || "Viajero", preferencias: { ...DEFAULT_PROFILE.preferencias, ...(p.preferencias || {}) } };
}

function normalizeSchedule(s) {
  if (!s) return null;
  if ("checkIn" in s) return { check_in: s.checkIn, check_out: s.checkOut, hora_llegada: s.arrivalTime, hora_salida: s.departureTime, huespedes: s.guests };
  return s;
}

function normalizeReservation(r) {
  const created = r.created_at ?? r.createdAt ?? Date.now();
  return {
    id: r.id, hotel_id: r.hotel_id ?? r.hotel.id, hotel: r.hotel, status: r.status, schedule: normalizeSchedule(r.schedule),
    checklist: r.checklist || BASE_CHECKLIST.map((text) => ({ id: createId(), text, done: false })),
    chat_id: r.chat_id ?? null, created_at: created, scheduled_at: r.scheduled_at ?? r.scheduledAt ?? null, updated_at: r.updated_at ?? created,
  };
}

const normalizeFavorite = (f) => ({ key: f.key, card: f.card, saved_at: f.saved_at ?? f.savedAt ?? Date.now() });
const fromServerChat = (c) => ({ id: c.id, title: c.title, messages: c.messages, context: c.context, updatedAt: c.updated_at });

/** Campos de la tarjeta que se guardan con la reserva o el favorito. */
function snapshot(card) {
  const keys = ["id", "type", "title", "subtitle", "image_url", "rating", "tags", "clima", "price_per_night_cop",
    "price_per_day_cop", "nights", "days", "estimated_cost_cop", "metrics"];
  return Object.fromEntries(keys.filter((k) => card[k] !== undefined && card[k] !== null).map((k) => [k, card[k]]));
}

/** Presupuesto del hospedaje: noches x habitaciones (2 personas c/u) x precio por noche. Igual que el backend. */
export function reservationBudget(reservation) {
  const { hotel, schedule } = reservation;
  const nights = nightsBetween(schedule?.check_in, schedule?.check_out) || hotel.nights || 1;
  const rooms = Math.max(1, Math.ceil((schedule?.huespedes || 1) / 2));
  return { nights, rooms, total: (hotel.price_per_night_cop || 0) * nights * rooms };
}

/** Contexto inicial para el chat con las preferencias guardadas (la IA las tiene en cuenta). */
export function contextFromProfile(profile) {
  const p = profile.preferencias || {};
  const ctx = {};
  if (p.presupuesto_cop >= 50000) ctx.presupuesto_cop = p.presupuesto_cop;
  if (p.estilos?.length) ctx.estilos = p.estilos;
  if (p.clima) ctx.clima_preferido = p.clima;
  if (p.acompanantes) ctx.acompanantes = p.acompanantes;
  return ctx;
}

/** Contexto que se envía al chat: lo dicho en la conversación manda; el perfil completa lo que falte. */
export function chatContextWithProfile(profile, chatContext) {
  const known = Object.fromEntries(
    Object.entries(chatContext || {}).filter(([, v]) => v !== null && v !== undefined && v !== "" && !(Array.isArray(v) && v.length === 0))
  );
  return { ...contextFromProfile(profile), ...known };
}

// ---------------- Cola de operaciones pendientes ----------------
const OPS = {
  createReservation: (r) => api.createReserva({ id: r.id, hotel_id: r.hotel_id, noches: r.hotel.nights || 2, chat_id: r.chat_id, created_at: r.created_at }),
  schedule: ({ id, schedule }) => api.scheduleReserva(id, schedule),
  checklist: ({ id, items }) => api.updateChecklist(id, items),
  cancelReservation: ({ id }) => api.cancelReserva(id),
  addFavorite: ({ card }) => api.addFavorito(card),
  deleteFavorite: ({ key }) => api.deleteFavorito(key),
  profile: (patch) => api.updatePerfil(patch),
  upsertChat: (chat) => api.upsertChat(chat),
  deleteChat: ({ id }) => api.deleteChat(id),
  clearChats: () => api.clearChats(),
};
const isOffline = (error) => error instanceof api.BackendOfflineError || error?.status === 408 || error?.status === 503;

const TravelStoreContext = createContext(null);

export function TravelStoreProvider({ children }) {
  const [chats, setChats] = usePersistentState(KEYS.chats, () => [createChat()]);
  const [rawReservations, setReservations] = usePersistentState(KEYS.reservations, []);
  const [rawFavorites, setFavorites] = usePersistentState(KEYS.favorites, []);
  const [rawProfile, setProfile] = usePersistentState(KEYS.profile, DEFAULT_PROFILE);
  const [syncState, setSyncState] = useState("pendiente"); // pendiente | sincronizado | local
  const syncing = useRef(false);
  const profileTimer = useRef(null);

  const reservations = useMemo(() => (rawReservations || []).map(normalizeReservation), [rawReservations]);
  const favorites = useMemo(() => (rawFavorites || []).map(normalizeFavorite), [rawFavorites]);
  const profile = useMemo(() => normalizeProfile(rawProfile), [rawProfile]);
  const safeChats = Array.isArray(chats) && chats.length ? chats : [createChat()];

  /** Ejecuta en el backend; si no hay conexión guarda la operación en la cola. */
  const run = useCallback(async (type, payload) => {
    try {
      const result = await OPS[type](payload);
      setSyncState("sincronizado");
      return result;
    } catch (error) {
      if (isOffline(error)) {
        saveJSON(KEYS.outbox, [...loadJSON(KEYS.outbox, []), { type, payload }]);
        setSyncState("local");
      }
      return null;
    }
  }, []);

  /** Reenvía la cola y adopta el estado del servidor. Primera vez: sube lo que había solo en este navegador. */
  const syncNow = useCallback(async () => {
    if (syncing.current) return;
    syncing.current = true;
    try {
      if (!loadJSON(KEYS.migrated, false)) {
        const migration = [
          ...reservations.flatMap((r) => [
            { type: "createReservation", payload: r },
            ...(r.schedule ? [{ type: "schedule", payload: { id: r.id, schedule: r.schedule } }] : []),
          ]),
          ...favorites.map((f) => ({ type: "addFavorite", payload: { card: f.card } })),
          ...safeChats.filter((c) => c.messages.length).map((c) => ({ type: "upsertChat", payload: c })),
          ...(rawProfile && JSON.stringify(profile) !== JSON.stringify(DEFAULT_PROFILE) ? [{ type: "profile", payload: profile }] : []),
        ];
        saveJSON(KEYS.outbox, [...migration, ...loadJSON(KEYS.outbox, [])]);
      }
      const queue = loadJSON(KEYS.outbox, []);
      while (queue.length) {
        try {
          await OPS[queue[0].type](queue[0].payload);
        } catch (error) {
          if (isOffline(error)) throw error; // seguimos sin conexión: la cola queda igual
          // 404/409/422: la operación ya no aplica, se descarta.
        }
        queue.shift();
        saveJSON(KEYS.outbox, queue);
      }
      saveJSON(KEYS.migrated, true);
      const state = await api.fetchSyncState();
      setReservations(state.perfil.viajes.map(normalizeReservation));
      setFavorites(state.perfil.favoritos.map(normalizeFavorite));
      // Si hay un cambio de perfil esperando a enviarse, gana el del navegador (no se pisa con el del servidor).
      if (!profileTimer.current) setProfile({ nombre: state.perfil.nombre, preferencias: state.perfil.preferencias });
      setChats((local) => {
        const server = state.chats.map(fromServerChat);
        const ids = new Set(server.map((c) => c.id));
        const emptyLocal = (local || []).filter((c) => !ids.has(c.id) && c.messages.length === 0);
        return [...emptyLocal, ...server].length ? [...emptyLocal, ...server] : [createChat()];
      });
      setSyncState("sincronizado");
    } catch {
      setSyncState("local");
    } finally {
      syncing.current = false;
    }
  }, [favorites, profile, rawProfile, reservations, safeChats, setChats, setFavorites, setProfile, setReservations]);

  const syncRef = useRef(syncNow);
  syncRef.current = syncNow;
  useEffect(() => {
    syncRef.current();
  }, []);

  // ---------------- Chats ----------------
  const addChat = useCallback((chat) => setChats((list) => [chat, ...(list || [])]), [setChats]);
  const updateChat = useCallback(
    (chatId, updater) => setChats((list) => (list || []).map((c) => (c.id === chatId ? { ...updater(c), updatedAt: Date.now() } : c))),
    [setChats]
  );
  const deleteChat = useCallback(
    (chatId) => {
      const chat = safeChats.find((c) => c.id === chatId);
      setChats((list) => {
        const rest = (list || []).filter((c) => c.id !== chatId);
        return rest.length ? rest : [createChat()];
      });
      if (chat?.messages.length) run("deleteChat", { id: chatId });
    },
    [run, safeChats, setChats]
  );
  const clearChats = useCallback(() => {
    const fresh = createChat();
    setChats([fresh]);
    run("clearChats");
    return fresh;
  }, [run, setChats]);

  // ---------------- Reservas ----------------
  const replaceReservation = useCallback(
    (server) => server && setReservations((list) => (list || []).map((r) => (r.id === server.id ? normalizeReservation(server) : r))),
    [setReservations]
  );
  const reservationForHotel = useCallback((hotelId) => reservations.find((r) => r.hotel_id === hotelId), [reservations]);

  const reserveHotel = useCallback(
    async (card, chatId = null) => {
      if (reservationForHotel(card.id)) return; // evita duplicados (y el backend también lo valida)
      const local = normalizeReservation({ id: createId(), hotel: snapshot(card), status: "reservado", schedule: null, chat_id: chatId, created_at: Date.now() });
      setReservations((list) => [local, ...(list || [])]);
      replaceReservation(await run("createReservation", local));
    },
    [replaceReservation, reservationForHotel, run, setReservations]
  );

  const scheduleReservation = useCallback(
    (reservationId, schedule) => {
      const current = reservations.find((r) => r.id === reservationId);
      if (!current) return null;
      const updated = { ...current, status: "agendado", schedule, scheduled_at: Date.now(), updated_at: Date.now() };
      setReservations((list) => (list || []).map((r) => (r.id === reservationId ? updated : r)));
      run("schedule", { id: reservationId, schedule }).then(replaceReservation);
      return updated;
    },
    [replaceReservation, reservations, run, setReservations]
  );

  const updateChecklist = useCallback(
    (reservationId, items) => {
      setReservations((list) => (list || []).map((r) => (r.id === reservationId ? { ...r, checklist: items, updated_at: Date.now() } : r)));
      run("checklist", { id: reservationId, items });
    },
    [run, setReservations]
  );

  const cancelReservation = useCallback(
    (reservationId) => {
      setReservations((list) => (list || []).filter((r) => r.id !== reservationId));
      run("cancelReservation", { id: reservationId });
    },
    [run, setReservations]
  );

  // ---------------- Favoritos ----------------
  const isFavorite = useCallback((card) => favorites.some((f) => f.key === `${card.type}-${card.id}`), [favorites]);
  const toggleFavorite = useCallback(
    (card) => {
      const key = `${card.type}-${card.id}`;
      if (favorites.some((f) => f.key === key)) {
        setFavorites((list) => (list || []).filter((f) => f.key !== key));
        run("deleteFavorite", { key });
      } else {
        const fav = { key, card: snapshot(card), saved_at: Date.now() };
        setFavorites((list) => [fav, ...(list || [])]);
        run("addFavorite", { card: fav.card });
      }
    },
    [favorites, run, setFavorites]
  );

  // ---------------- Perfil (se envía 600 ms después del último cambio) ----------------
  const updateProfile = useCallback(
    (patch) => {
      const next = { nombre: patch.nombre ?? profile.nombre, preferencias: { ...profile.preferencias, ...(patch.preferencias || {}) } };
      setProfile(next);
      clearTimeout(profileTimer.current);
      const budget = next.preferencias.presupuesto_cop;
      const valid = budget === null || (budget >= 50000 && budget <= 100000000);
      profileTimer.current = null;
      if (valid) {
        profileTimer.current = setTimeout(() => {
          profileTimer.current = null;
          run("profile", next);
        }, 600);
      }
    },
    [profile, run, setProfile]
  );

  const value = useMemo(
    () => ({
      chats: safeChats, reservations, activeReservations: reservations, favorites, profile, syncState,
      addChat, updateChat, deleteChat, clearChats, syncNow,
      reservationForHotel, reserveHotel, scheduleReservation, updateChecklist, cancelReservation,
      isFavorite, toggleFavorite, updateProfile,
    }),
    [safeChats, reservations, favorites, profile, syncState, addChat, updateChat, deleteChat, clearChats, syncNow,
      reservationForHotel, reserveHotel, scheduleReservation, updateChecklist, cancelReservation, isFavorite, toggleFavorite, updateProfile]
  );

  return <TravelStoreContext.Provider value={value}>{children}</TravelStoreContext.Provider>;
}

export function useTravelStore() {
  const store = useContext(TravelStoreContext);
  if (!store) throw new Error("useTravelStore debe usarse dentro de <TravelStoreProvider>");
  return store;
}
