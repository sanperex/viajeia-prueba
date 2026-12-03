import { Mic, Sparkles } from "lucide-react";
import { QUICK_MODES } from "./QuickModes";

const HIGHLIGHTS = [
  { value: "100", label: "destinos en 28 departamentos" },
  { value: "201", label: "hoteles para reservar" },
  { value: "COP", label: "presupuesto siempre respetado" },
];

export default function WelcomeScreen({ onPick, name }) {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col items-center px-2 py-8 text-center animate-fade-up sm:py-12">
      <span className="mb-5 inline-flex items-center gap-1.5 rounded-full bg-menta-50 px-3 py-1 text-xs font-semibold text-menta-800 ring-1 ring-menta-100">
        <Sparkles className="h-3.5 w-3.5" /> Recomendaciones con Machine Learning real
      </span>
      <h1 className="font-display text-4xl font-semibold leading-tight text-pizarra-800 sm:text-5xl">
        {name && name !== "Viajero" ? `${name}, ¿a` : "¿A"} qué rincón de <span className="text-cielo-600">Colombia</span> te vas?
      </h1>
      <p className="mt-4 max-w-xl text-base text-pizarra-500">
        Elige cómo quieres planear. Escribe o dicta con <Mic className="inline h-4 w-4" /> y te recomiendo destinos y hoteles que caben
        en tu bolsillo.
      </p>

      <div className="mt-8 grid w-full gap-4 sm:grid-cols-2">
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
            <span className="min-w-0">
              <span className="block font-semibold text-pizarra-800">{label}</span>
              <span className="mt-0.5 block text-sm text-pizarra-500">{hint}</span>
              <span className="mt-2 block text-xs italic text-cielo-700">“{text}”</span>
            </span>
          </button>
        ))}
      </div>

      <dl className="mt-10 grid w-full grid-cols-3 gap-3">
        {HIGHLIGHTS.map((item) => (
          <div key={item.label} className="rounded-2xl bg-cielo-50 px-3 py-4">
            <dt className="font-display text-2xl font-semibold text-cielo-700">{item.value}</dt>
            <dd className="mt-1 text-[11px] leading-tight text-pizarra-500">{item.label}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
