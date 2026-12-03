import { useState } from "react";
import { reservationBudget } from "../../store/TravelStore";
import { formatCOP, isoDateFromToday, nightsBetween } from "../../utils/format";

/** Formulario de agendamiento: check-in/check-out, horarios y huéspedes. */
export default function ScheduleForm({ reservation, onSave, onCancel }) {
  const defaultNights = reservation.hotel.nights || 2;
  const [form, setForm] = useState(
    () =>
      reservation.schedule || {
        check_in: isoDateFromToday(7),
        check_out: isoDateFromToday(7 + defaultNights),
        hora_llegada: "15:00",
        hora_salida: "12:00",
        huespedes: 2,
      }
  );
  const [error, setError] = useState("");
  const set = (key) => (event) => setForm((f) => ({ ...f, [key]: key === "huespedes" ? Number(event.target.value) : event.target.value }));

  const nights = nightsBetween(form.check_in, form.check_out);
  const { total, rooms } = reservationBudget({ ...reservation, schedule: form });

  const submit = (event) => {
    event.preventDefault();
    if (!form.check_in || !form.check_out) return setError("Elige las dos fechas.");
    if (form.check_in < isoDateFromToday(0)) return setError("El check-in no puede ser en el pasado.");
    if (nights < 1) return setError("El check-out debe ser después del check-in.");
    if (nights > 60) return setError("La estadía máxima es de 60 noches.");
    if (!form.hora_llegada || !form.hora_salida) return setError("Indica los horarios de llegada y salida.");
    setError("");
    onSave(form);
  };

  return (
    <form onSubmit={submit} className="space-y-4" noValidate>
      <div className="grid grid-cols-2 gap-3">
        <label>
          <span className="label">Check-in</span>
          <input type="date" className="field" value={form.check_in} min={isoDateFromToday(0)} onChange={set("check_in")} required />
        </label>
        <label>
          <span className="label">Check-out</span>
          <input type="date" className="field" value={form.check_out} min={form.check_in} onChange={set("check_out")} required />
        </label>
        <label>
          <span className="label">Hora de llegada</span>
          <input type="time" className="field" value={form.hora_llegada} onChange={set("hora_llegada")} required />
        </label>
        <label>
          <span className="label">Hora de salida</span>
          <input type="time" className="field" value={form.hora_salida} onChange={set("hora_salida")} required />
        </label>
        <label className="col-span-2">
          <span className="label">Huéspedes</span>
          <select className="field" value={form.huespedes} onChange={set("huespedes")}>
            {[1, 2, 3, 4, 5, 6].map((n) => (
              <option key={n} value={n}>{n} {n === 1 ? "persona" : "personas"}</option>
            ))}
          </select>
        </label>
      </div>

      <p className="rounded-xl bg-durazno-50 px-3 py-2.5 text-sm text-pizarra-700 ring-1 ring-durazno-100">
        {nights > 0 ? (
          <>
            {nights} {nights === 1 ? "noche" : "noches"} · {rooms} {rooms === 1 ? "habitación" : "habitaciones"} ≈{" "}
            <b className="tabular-nums">{formatCOP(total)}</b>
          </>
        ) : (
          "Elige fechas válidas para calcular el presupuesto."
        )}
      </p>

      {error && <p className="text-sm font-medium text-rose-600" role="alert">{error}</p>}

      <div className="flex gap-2">
        {onCancel && (
          <button type="button" className="btn-secondary flex-1" onClick={onCancel}>
            Cancelar
          </button>
        )}
        <button type="submit" className="btn-primary flex-1">Guardar agenda</button>
      </div>
    </form>
  );
}
