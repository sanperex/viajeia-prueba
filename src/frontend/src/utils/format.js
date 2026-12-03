// Utilidades de formato y persistencia local.

const COP_FORMATTER = new Intl.NumberFormat("es-CO", {
  style: "currency",
  currency: "COP",
  maximumFractionDigits: 0,
});

/** 1500000 -> "$ 1.500.000" */
export function formatCOP(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "—";
  return COP_FORMATTER.format(Number(value));
}

export function createId() {
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
}

export function relativeTime(timestamp) {
  const diffMin = Math.round((Date.now() - timestamp) / 60000);
  if (diffMin < 1) return "Ahora";
  if (diffMin < 60) return `Hace ${diffMin} min`;
  const diffH = Math.round(diffMin / 60);
  if (diffH < 24) return `Hace ${diffH} h`;
  return new Date(timestamp).toLocaleDateString("es-CO", { day: "numeric", month: "short" });
}

/** Lectura segura de LocalStorage (puede fallar en modo privado). */
export function loadJSON(key, fallback) {
  try {
    const raw = window.localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

export function saveJSON(key, value) {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
  } catch {
    /* almacenamiento lleno o bloqueado: se ignora */
  }
}

/** "2026-12-24" -> "mié, 24 dic 2026" (fecha local, sin desfase de zona horaria). */
export function formatDate(isoDate) {
  if (!isoDate) return "—";
  const [y, m, d] = isoDate.split("-").map(Number);
  return new Date(y, m - 1, d).toLocaleDateString("es-CO", { weekday: "short", day: "numeric", month: "short", year: "numeric" });
}

/** Noches entre dos fechas ISO (0 si son inválidas o están al revés). */
export function nightsBetween(checkIn, checkOut) {
  if (!checkIn || !checkOut) return 0;
  const diff = (new Date(`${checkOut}T00:00:00`) - new Date(`${checkIn}T00:00:00`)) / 86400000;
  return Number.isFinite(diff) && diff > 0 ? Math.round(diff) : 0;
}

/** Fecha ISO de hoy + n días, en hora local. */
export function isoDateFromToday(offsetDays = 0) {
  const date = new Date();
  date.setDate(date.getDate() + offsetDays);
  const pad = (n) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

/** "Juan Pérez" -> "JP" */
export function initials(name) {
  return (name || "V").trim().split(/\s+/).slice(0, 2).map((p) => p[0]?.toUpperCase()).join("") || "V";
}
