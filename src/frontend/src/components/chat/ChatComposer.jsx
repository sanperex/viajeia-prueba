import { forwardRef, useEffect, useImperativeHandle, useRef } from "react";
import { SendHorizontal } from "lucide-react";
import QuickModes from "./QuickModes";
import VoiceControls, { stopSpeaking } from "./VoiceControls";

/** Barra de entrada: chips de modos + texto + voz + enviar. */
const ChatComposer = forwardRef(function ChatComposer(
  { value, onChange, onSend, isLoading, handsFree, onToggleHandsFree, notice, onNotice },
  ref
) {
  const textareaRef = useRef(null);
  const voiceRef = useRef(null);

  useImperativeHandle(ref, () => ({
    focus: () => textareaRef.current?.focus(),
    startListening: () => voiceRef.current?.startListening(),
  }));

  useEffect(() => {
    const textarea = textareaRef.current;
    if (!textarea) return;
    textarea.style.height = "auto";
    textarea.style.height = `${Math.min(textarea.scrollHeight, 160)}px`;
  }, [value]);

  const pickMode = (text) => {
    onChange(text);
    requestAnimationFrame(() => {
      const el = textareaRef.current;
      el?.focus();
      el?.setSelectionRange(text.length, text.length);
    });
  };

  return (
    <div className="border-t border-pizarra-100 bg-white px-4 pb-4 pt-3 sm:px-6">
      <div className="mx-auto max-w-4xl">
        {notice && (
          <p className="mb-2 rounded-xl bg-durazno-50 px-3 py-2 text-xs font-medium text-durazno-900 ring-1 ring-durazno-100 animate-fade-up" role="alert">
            {notice}
          </p>
        )}
        <QuickModes onPick={pickMode} disabled={isLoading} />
        <form
          className="flex items-end gap-2 rounded-2xl border border-pizarra-200 bg-white p-2 pl-4 shadow-soft transition focus-within:border-cielo-300 focus-within:shadow-ring"
          onSubmit={(event) => {
            event.preventDefault();
            onSend(value);
          }}
        >
          <textarea
            ref={textareaRef}
            value={value}
            onChange={(event) => onChange(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                onSend(value);
              }
            }}
            rows={1}
            maxLength={600}
            placeholder="Ej: 1 millón para 4 días de playa…"
            className="max-h-40 min-h-[44px] flex-1 resize-none bg-transparent py-3 text-sm text-pizarra-800 placeholder:text-pizarra-400 focus:outline-none"
            aria-label="Mensaje para ViajaIA"
          />
          <VoiceControls
            ref={voiceRef}
            disabled={isLoading}
            handsFree={handsFree}
            onToggleHandsFree={() => {
              if (handsFree) stopSpeaking();
              onToggleHandsFree();
            }}
            onTranscript={onChange}
            onFinalTranscript={(text) => (handsFree ? onSend(text) : onChange(text))}
            onError={onNotice}
          />
          <button
            type="submit"
            disabled={isLoading || !value.trim()}
            className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-cielo-600 text-white shadow-soft transition hover:bg-cielo-700 disabled:cursor-not-allowed disabled:opacity-40"
            aria-label="Enviar mensaje"
          >
            <SendHorizontal className="h-5 w-5" />
          </button>
        </form>
        <p className="mt-2 text-center text-[11px] text-pizarra-400">
          Precios estimados en COP · Hoteles y reservas de demostración · Tu voz se procesa en el navegador y no se guarda.
        </p>
      </div>
    </div>
  );
});

export default ChatComposer;
