// Cliente HTTP de ViajaIA: habla directamente con FastAPI (sin mocks).
// La URL se puede cambiar con la variable de entorno VITE_API_URL.

export const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
/** Usuario con el que se guardan chats, reservas y perfil en el backend. */
export const USER_ID = import.meta.env.VITE_USER_ID || "demo";
const REQUEST_TIMEOUT_MS = 20000;

export class BackendOfflineError extends Error {
  constructor() {
    super(
      "No pude conectarme con el servidor de ViajaIA. Verifica que el backend esté encendido " +
        "(uvicorn src.backend.main:app --port 8000)."
    );
    this.name = "BackendOfflineError";
  }
}

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request(path, options = {}) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      signal: controller.signal,
      headers: { "Content-Type": "application/json", "X-User-Id": USER_ID, ...(options.headers || {}) },
    });
  } catch (error) {
    if (error.name === "AbortError") {
      throw new ApiError("El servidor tardó demasiado en responder. Intenta de nuevo.", 408);
    }
    throw new BackendOfflineError();
  } finally {
    clearTimeout(timeoutId);
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }
  if (!response.ok) {
    const detail = data?.detail || "Ocurrió un error inesperado en el servidor.";
    throw new ApiError(typeof detail === "string" ? detail : "Datos inválidos.", response.status);
  }
  return data;
}

const json = (method, body) => ({ method, body: body === undefined ? undefined : JSON.stringify(body) });

/** Envía un turno de conversación y el contexto acumulado. Con `chatId` el backend guarda el turno. */
export function sendChatMessage(message, context = {}, chatId = null) {
  return request("/api/chat", json("POST", { message, context, ...(chatId ? { chat_id: chatId } : {}) }));
}

/** Estado del backend y de los modelos cargados. */
export function checkHealth() {
  return request("/api/health");
}

const qs = (params = {}) => {
  const query = new URLSearchParams(
    Object.entries(params).filter(([, value]) => value !== undefined && value !== null && value !== "")
  ).toString();
  return query ? `?${query}` : "";
};

// ---------------- Catálogo ----------------
export const fetchDestinos = (params) => request(`/api/destinos${qs(params)}`);
export const fetchHoteles = (params) => request(`/api/hoteles${qs(params)}`);
export const fetchPresupuesto = (destino, dias) => request(`/api/presupuesto${qs({ destino, dias })}`);

// ---------------- Usuario: estado completo ----------------
export const fetchSyncState = () => request("/api/sync");

// ---------------- Reservas y agenda ----------------
export const fetchReservas = () => request("/api/reservas");
export const createReserva = (payload) => request("/api/reservas", json("POST", payload));
export const scheduleReserva = (id, schedule) => request(`/api/reservas/${id}/agenda`, json("PUT", schedule));
export const updateChecklist = (id, items) => request(`/api/reservas/${id}/checklist`, json("PUT", { items }));
export const cancelReserva = (id) => request(`/api/reservas/${id}`, json("DELETE"));
export const fetchNotificaciones = () => request("/api/notificaciones");

// ---------------- Chats ----------------
export const fetchChats = () => request("/api/chats");
export const upsertChat = (chat) =>
  request(`/api/chats/${chat.id}`, json("PUT", { title: chat.title, messages: chat.messages, context: chat.context, updated_at: chat.updatedAt }));
export const deleteChat = (id) => request(`/api/chats/${id}`, json("DELETE"));
export const clearChats = () => request("/api/chats", json("DELETE"));

// ---------------- Favoritos y perfil ----------------
export const addFavorito = (card) => request("/api/favoritos", json("POST", { card }));
export const deleteFavorito = (key) => request(`/api/favoritos/${key}`, json("DELETE"));
export const fetchPerfil = () => request("/api/perfil");
export const updatePerfil = (patch) => request("/api/perfil", json("PUT", patch));
