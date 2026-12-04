import { BedDouble, Calculator, Heart, Wallet } from "lucide-react";

/** Los 4 modos de conversación. `text` es un ejemplo que el usuario puede editar antes de enviar. */
export const QUICK_MODES = [
  {
    icon: Wallet,
    label: "Tengo presupuesto",
    hint: "Te digo a dónde ir y dónde dormir con tu plata",
    text: "Tengo $1.200.000 COP, ¿qué destinos me recomiendas?",
    tone: "bg-durazno-50 text-durazno-700 ring-durazno-100",
  },
  {
    icon: Calculator,
    label: "¿Cuánto necesito?",
    hint: "Desglose de hospedaje, comida, transporte y actividades",
    text: "Quiero ir 4 días a Cartagena, ¿cuánto presupuesto necesito?",
    tone: "bg-cielo-50 text-cielo-700 ring-cielo-100",
  },
  {
    icon: Heart,
    label: "Por mis gustos",
    hint: "Playa tranquila, aventura, comida, en pareja o familia",
    text: "Busco playa tranquila para ir en pareja, ¿qué me recomiendas?",
    tone: "bg-rose-50 text-rose-600 ring-rose-100",
  },
  {
    icon: BedDouble,
    label: "Hoteles por ciudad",
    hint: "Tarjetas listas para reservar",
    text: "Hoteles en Cartagena",
    tone: "bg-menta-50 text-menta-700 ring-menta-100",
  },
];

/** Chips encima del input: rellenan un ejemplo para que el usuario lo ajuste. */
export default function QuickModes({ onPick, disabled }) {
  return (
    <div className="no-scrollbar -mx-1 mb-3 flex gap-2 overflow-x-auto px-1 pb-1" role="toolbar" aria-label="Modos de conversación">
      {QUICK_MODES.map(({ icon: Icon, label, text, hint }) => (
        <button key={label} type="button" className="chip flex-none py-1.5 text-xs" onClick={() => onPick(text)} disabled={disabled} title={hint}>
          <Icon className="h-3.5 w-3.5" /> {label}
        </button>
      ))}
    </div>
  );
}
