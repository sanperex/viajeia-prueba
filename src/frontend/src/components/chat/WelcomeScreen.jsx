import { ArrowRight, Mic, Settings2, ShieldCheck, Sparkles } from "lucide-react";
import { QUICK_MODES } from "./QuickModes";
import { formatCOP } from "../../utils/format";

const HERO_IMAGE = "https://images.unsplash.com/photo-1534943441045-1009d7cb0bb9?auto=format&fit=crop&w=1600&q=80";
const POPULAR = ["Medellín", "Cartagena", "Salento", "San Andrés", "Villa de Leyva", "Santa Marta"];

/** Lo que la IA ya sabe de tus gustos (perfil de "Mis viajes"). */
function PreferencesStrip({ preferencias, onEdit }) {
  const p = preferencias || {};
  const items = [
    p.presupuesto_cop && formatCOP(p.presupuesto_cop),
    p.clima && `Clima ${p.clima}`,
    ...(p.estilos || []),
    p.acompanantes && { solo: "Viajo solo/a", pareja: "En pareja", familia: "En familia", amigos: "Con amigos" }[p.acompanantes],
  ].filter(Boolean);

  return (
    <div className="mt-6 flex w-full flex-col items-start gap-3 rounded-2xl border border-pizarra-100 bg-white/80 p-4 text-left shadow-soft backdrop-blur sm:flex-row sm:items-center">
      <span className="flex h-10 w-10 flex-none items-center justify-center rounded-xl bg-menta-50 text-menta-700 ring-1 ring-menta-100">
        <Sparkles className="h-5 w-5" />
      </span>
      <div className="min-w-0 flex-1">
        <p className="text-sm font-semibold text-pizarra-800">
          {items.length ? "La IA ya conoce tus gustos" : "Cuéntale a la IA qué te gusta"}
        </p>
        {items.length ? (
          <ul className="mt-1.5 flex flex-wrap gap-1.5" aria-label="Preferencias guardadas">
            {items.map((item) => (
              <li key={item} className="rounded-full bg-cielo-50 px-2.5 py-0.5 text-xs font-medium text-cielo-800 ring-1 ring-cielo-100 first-letter:uppercase">
                {item}
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-0.5 text-xs text-pizarra-500">Guarda tu presupuesto, clima y estilo de viaje y no tendrás que repetirlos en cada chat.</p>
        )}
      </div>
      <button type="button" onClick={onEdit} className="btn-secondary flex-none py-2 text-xs">
        <Settings2 className="h-4 w-4" /> {items.length ? "Editar" : "Configurar"}
      </button>
    </div>
  );
}

export default function WelcomeScreen({ onPick, name, preferencias, stats, onEditPreferences }) {
  const highlights = [
    { value: stats?.destinos ?? "—", label: "destinos en Colombia" },
    { value: stats?.hoteles ?? "—", label: "hoteles para reservar" },
    { value: "COP", label: "presupuesto siempre respetado" },
  ];

  return (
    <div className="mx-auto w-full max-w-4xl py-6 animate-fade-up sm:py-8">
      {/* Portada */}
      <section className="relative overflow-hidden rounded-3xl bg-pizarra-900 shadow-lift">
        <img src={HERO_IMAGE} alt="" aria-hidden="true" className="absolute inset-0 h-full w-full object-cover opacity-60" />
        <div className="absolute inset-0 bg-gradient-to-t from-pizarra-950/90 via-pizarra-900/50 to-cielo-900/20" />
        <div className="relative px-6 pb-7 pt-16 sm:px-10 sm:pb-9 sm:pt-24">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-xs font-semibold text-white ring-1 ring-white/25 backdrop-blur">
            <Sparkles className="h-3.5 w-3.5" /> Recomendaciones con Machine Learning real
          </span>
          <h1 className="mt-4 max-w-2xl font-display text-3xl font-semibold leading-tight text-white sm:text-5xl">
            {name && name !== "Viajero" ? `${name}, ¿a` : "¿A"} qué rincón de <span className="text-cielo-200">Colombia</span> te vas?
          </h1>
          <p className="mt-3 max-w-xl text-sm text-white/80 sm:text-base">
            Escribe o dicta con <Mic className="inline h-4 w-4" aria-label="micrófono" /> tu plan y te recomiendo destinos, cosas que hacer y
            hoteles que caben en tu bolsillo.
          </p>
          <div className="mt-5 flex flex-wrap gap-2" aria-label="Destinos populares">
            {POPULAR.map((place) => (
              <button
                key={place}
                type="button"
                onClick={() => onPick(place === "Cartagena" ? "Hoteles en Cartagena" : `Quiero ir a ${place}`)}
                className="rounded-full bg-white/10 px-3 py-1.5 text-xs font-semibold text-white ring-1 ring-white/25 backdrop-blur transition hover:bg-white hover:text-pizarra-800"
              >
                {place}
              </button>
            ))}
          </div>
        </div>
      </section>

      <PreferencesStrip preferencias={preferencias} onEdit={onEditPreferences} />

      {/* Modos de planear */}
      <h2 className="mb-3 mt-8 text-xs font-semibold uppercase tracking-wider text-pizarra-400">¿Cómo quieres planear?</h2>
      <div className="grid w-full gap-3 sm:grid-cols-2">
        {QUICK_MODES.map(({ icon: Icon, label, hint, text, tone }) => (
          <button
            key={label}
            type="button"
            onClick={() => onPick(text)}
            className="surface group flex items-start gap-4 p-5 text-left transition hover:-translate-y-0.5 hover:border-cielo-200 hover:shadow-lift"
          >
            <span className={`flex h-11 w-11 flex-none items-center justify-center rounded-xl ring-1 ${tone}`}>
              <Icon className="h-5 w-5" />
            </span>
            <span className="min-w-0 flex-1">
              <span className="flex items-center justify-between gap-2 font-semibold text-pizarra-800">
                {label}
                <ArrowRight className="h-4 w-4 flex-none text-pizarra-300 transition group-hover:translate-x-0.5 group-hover:text-cielo-600" />
              </span>
              <span className="mt-0.5 block text-sm text-pizarra-500">{hint}</span>
              <span className="mt-2 block text-xs italic text-cielo-700">“{text}”</span>
            </span>
          </button>
        ))}
      </div>

      <dl className="mt-6 grid w-full grid-cols-3 divide-x divide-pizarra-100 rounded-2xl border border-pizarra-100 bg-white text-center shadow-soft">
        {highlights.map((item) => (
          <div key={item.label} className="px-3 py-4">
            <dt className="font-display text-2xl font-semibold tabular-nums text-cielo-700">{item.value}</dt>
            <dd className="mt-1 text-[11px] leading-tight text-pizarra-500">{item.label}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-4 flex items-center justify-center gap-1.5 text-[11px] text-pizarra-400">
        <ShieldCheck className="h-3.5 w-3.5" /> Solo destinos nacionales · precios de referencia por persona
      </p>
    </div>
  );
}
