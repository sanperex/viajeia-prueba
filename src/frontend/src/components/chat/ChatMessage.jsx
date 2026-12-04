import { useState } from "react";
import { AlertTriangle, BedDouble, Check, Compass, Copy, LayoutGrid, MapPinned, RefreshCw, Sparkles, Volume2 } from "lucide-react";
import RecommendationCard from "../cards/RecommendationCard";
import { speakText } from "./VoiceControls";

const MODE_LABELS = {
  presupuesto: "Modo: tengo presupuesto",
  estimacion: "Modo: ¿cuánto necesito?",
  gustos: "Modo: por gustos",
  hoteles: "Modo: hoteles por ciudad",
};

export function ThinkingIndicator({ compact = false }) {
  return (
    <div className="flex gap-3 animate-fade-up" role="status" aria-live="polite">
      <div className="hidden h-9 w-9 flex-none items-center justify-center rounded-2xl bg-cielo-100 sm:flex">
        <Compass className="h-4 w-4 animate-spin text-cielo-600 [animation-duration:2.5s]" />
      </div>
      <div className="w-full max-w-4xl space-y-4">
        <div className="inline-flex items-center gap-2 rounded-2xl rounded-tl-md border border-pizarra-100 bg-white px-4 py-3 text-sm text-pizarra-600 shadow-soft">
          Buscando destinos y hoteles para ti
          <span className="flex gap-1">
            {[0, 1, 2].map((i) => (
              <span
                key={i}
                className="h-1.5 w-1.5 rounded-full bg-cielo-400 animate-bounce-dot"
                style={{ animationDelay: `${i * 0.15}s` }}
              />
            ))}
          </span>
        </div>
        {!compact && <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
          {[0, 1, 2].map((i) => (
            <div key={i} className="overflow-hidden rounded-2xl border border-pizarra-100 bg-white">
              <div className="skeleton aspect-video rounded-none" />
              <div className="space-y-3 p-5">
                <div className="skeleton h-5 w-2/3" />
                <div className="skeleton h-4 w-1/2" />
                <div className="skeleton h-9 w-1/3" />
              </div>
            </div>
          ))}
        </div>}
      </div>
    </div>
  );
}

const MONEY = /(\$\s?\d{1,3}(?:\.\d{3})*(?:\s?COP)?)/g;

/** Resalta los montos en pesos para que se lean de un vistazo. */
function withMoney(text) {
  return text.split(MONEY).map((part, i) =>
    i % 2 ? (
      <strong key={i} className="font-semibold text-pizarra-900">
        {part}
      </strong>
    ) : (
      part
    ),
  );
}

/** Texto del asistente: párrafo principal + "Imperdibles" como lista de chips. */
function RichReply({ text }) {
  const match = text.match(/Imperdibles: (.+?)\.(?= |$)/);
  if (!match) return <p className="whitespace-pre-wrap">{withMoney(text)}</p>;
  const [before, after] = [text.slice(0, match.index).trim(), text.slice(match.index + match[0].length).trim()];
  const items = match[1].split(", ");
  return (
    <div className="space-y-3">
      <p className="whitespace-pre-wrap">{withMoney(before)}</p>
      <div>
        <p className="mb-1.5 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-pizarra-500">
          <Sparkles className="h-3.5 w-3.5 text-durazno-500" /> Imperdibles
        </p>
        <ul className="grid gap-1.5 sm:grid-cols-2">
          {items.map((item) => (
            <li key={item} className="flex items-start gap-2 rounded-xl bg-cielo-50/70 px-3 py-2 text-[13px] text-pizarra-700">
              <span className="mt-1.5 h-1.5 w-1.5 flex-none rounded-full bg-cielo-500" aria-hidden="true" />
              {item}
            </li>
          ))}
        </ul>
      </div>
      {after && <p className="whitespace-pre-wrap">{withMoney(after)}</p>}
    </div>
  );
}

function CopyButton({ text }) {
  const [copied, setCopied] = useState(false);
  return (
    <button
      type="button"
      onClick={() => {
        navigator.clipboard?.writeText(text).then(() => {
          setCopied(true);
          setTimeout(() => setCopied(false), 1500);
        });
      }}
      className="inline-flex items-center gap-1 rounded-full px-2 py-0.5 hover:bg-cielo-50 hover:text-cielo-700"
      aria-label="Copiar respuesta"
    >
      {copied ? <Check className="h-3 w-3 text-menta-600" /> : <Copy className="h-3 w-3" />} {copied ? "Copiado" : "Copiar"}
    </button>
  );
}

function CardGroup({ title, icon: Icon, cards, onOpenCard }) {
  if (!cards.length) return null;
  return (
    <section className="space-y-3">
      <h3 className="flex items-center gap-2 text-sm font-semibold text-pizarra-600">
        <Icon className="h-4 w-4 text-cielo-500" /> {title}
      </h3>
      <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
        {cards.map((card, index) => (
          <RecommendationCard key={`${card.type}-${card.id}`} card={card} index={index} onOpen={onOpenCard} />
        ))}
      </div>
    </section>
  );
}

/** Versión corta para el panel del chat: sin tarjetas, con botón para verlas en el centro. */
function CardsLink({ count, focused, onShowCards }) {
  if (!count) return null;
  return (
    <button
      type="button"
      onClick={onShowCards}
      className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-semibold transition ${
        focused ? "bg-cielo-600 text-white" : "bg-cielo-50 text-cielo-700 hover:bg-cielo-100"
      }`}
    >
      <LayoutGrid className="h-3.5 w-3.5" /> {focused ? `Viendo ${count} tarjetas` : `Ver ${count} tarjetas`}
    </button>
  );
}

export default function ChatMessage({ message, onSuggestion, onRetry, onOpenCard, isLast, compact = false, focused = false, onShowCards }) {
  if (message.role === "user") {
    return (
      <div className="flex justify-end animate-fade-up">
        <p className="max-w-[85%] whitespace-pre-wrap rounded-2xl rounded-br-md bg-cielo-100 px-4 py-3 text-sm leading-relaxed text-pizarra-800 sm:max-w-xl">
          {message.text}
        </p>
      </div>
    );
  }

  const isError = message.role === "error";
  const cards = message.cards || [];
  const destinations = cards.filter((c) => c.type === "destino");
  const hotels = cards.filter((c) => c.type === "hotel");
  return (
    <div className="flex gap-3 animate-fade-up">
      <div className={`hidden h-9 w-9 flex-none items-center justify-center rounded-2xl ${compact ? "" : "sm:flex"} ${isError ? "bg-rose-100" : "bg-cielo-100"}`}>
        {isError ? <AlertTriangle className="h-4 w-4 text-rose-600" /> : <Compass className="h-4 w-4 text-cielo-600" />}
      </div>
      <div className={`min-w-0 flex-1 ${compact ? "space-y-3" : "space-y-5"}`}>
        <div
          className={`max-w-3xl rounded-2xl rounded-tl-md px-4 py-3 text-sm leading-relaxed ${
            isError ? "border border-rose-200 bg-rose-50 text-rose-900" : "border border-pizarra-100 bg-white text-pizarra-800 shadow-soft"
          }`}
        >
          {isError ? <p className="whitespace-pre-wrap">{message.text}</p> : <RichReply text={message.text} />}
          {message.meta && (
            <div className="mt-2 flex flex-wrap items-center gap-2 border-t border-pizarra-100 pt-2 text-[11px] text-pizarra-400">
              <span className="rounded-full bg-cielo-50 px-2 py-0.5 font-semibold text-cielo-700">
                {MODE_LABELS[message.meta.mode] || message.meta.intentLabel}
              </span>
              <span>Confianza {Math.round(message.meta.confidence * 100)}%</span>
              <span className="ml-auto" />
              <CopyButton text={message.text} />
              <button
                type="button"
                onClick={() => speakText(message.text)}
                className="inline-flex items-center gap-1 rounded-full px-2 py-0.5 hover:bg-cielo-50 hover:text-cielo-700"
                aria-label="Escuchar respuesta"
              >
                <Volume2 className="h-3 w-3" /> Escuchar
              </button>
            </div>
          )}
          {isError && onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="mt-2 inline-flex items-center gap-1.5 rounded-full bg-rose-500 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-600"
            >
              <RefreshCw className="h-3.5 w-3.5" /> Reintentar
            </button>
          )}
        </div>

        {compact ? (
          <CardsLink count={cards.length} focused={focused} onShowCards={onShowCards} />
        ) : (<>
        <CardGroup
          title={destinations.length === 1 ? "Destino" : "Destinos recomendados"}
          icon={MapPinned}
          cards={destinations}
          onOpenCard={onOpenCard}
        />
        <CardGroup title="Hoteles para reservar" icon={BedDouble} cards={hotels} onOpenCard={onOpenCard} />
        </>)}

        {isLast && message.suggestions?.length > 0 && (
          <div className="flex flex-wrap gap-2">
            {message.suggestions.map((suggestion) => (
              <button key={suggestion} type="button" className="chip text-xs" onClick={() => onSuggestion(suggestion)}>
                {suggestion}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
