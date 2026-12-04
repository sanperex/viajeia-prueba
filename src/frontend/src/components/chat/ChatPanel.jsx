import { useEffect, useRef } from "react";
import { MessageCircle, PanelRightClose } from "lucide-react";
import ChatMessage, { ThinkingIndicator } from "./ChatMessage";

/**
 * Panel del chat a la derecha. En pantalla grande (lg+) empuja el contenido;
 * en celular/tablet se abre encima con un fondo que lo cierra al tocarlo.
 */
export default function ChatPanel({ open, onClose, messages, isLoading, focusedId, onFocus, onSuggestion, onOpenCard, lastError, onRetry, composer }) {
  const scrollRef = useRef(null);

  useEffect(() => {
    if (open) scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [open, messages.length, isLoading]);

  return (
    <>
      <div
        className={`fixed inset-0 z-30 bg-pizarra-900/20 backdrop-blur-sm transition lg:hidden ${open ? "opacity-100" : "pointer-events-none opacity-0"}`}
        onClick={onClose}
        aria-hidden="true"
      />
      <aside
        className={`fixed inset-y-0 right-0 z-40 flex w-full max-w-[26rem] flex-col border-l border-pizarra-100 bg-white shadow-2xl transition-transform duration-300 lg:static lg:z-auto lg:w-[26rem] lg:flex-none lg:shadow-none xl:w-[28rem] xl:max-w-[28rem] ${
          open ? "translate-x-0" : "translate-x-full lg:hidden"
        }`}
        aria-label="Chat con ViajaIA"
        aria-hidden={!open}
      >
        <div className="flex items-center gap-2 border-b border-pizarra-100 px-4 py-3">
          <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-cielo-100 text-cielo-600">
            <MessageCircle className="h-4 w-4" />
          </span>
          <p className="flex-1 font-semibold text-pizarra-800">Chat</p>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="Guardar chat" title="Guardar chat">
            <PanelRightClose className="h-5 w-5" />
          </button>
        </div>

        <div ref={scrollRef} className="scroll-soft flex-1 space-y-5 overflow-y-auto px-4 py-4">
          {messages.length === 0 && !isLoading && (
            <p className="rounded-2xl bg-cielo-50/70 px-4 py-3 text-sm text-pizarra-600">
              Escribe o dicta tu viaje: presupuesto, días, ciudad o gustos. Las tarjetas aparecen en el centro.
            </p>
          )}
          {messages.map((message, index) => (
            <ChatMessage
              key={message.id}
              compact
              message={message}
              isLast={index === messages.length - 1}
              focused={message.id === focusedId}
              onShowCards={() => onFocus(message.id)}
              onSuggestion={onSuggestion}
              onOpenCard={onOpenCard}
              onRetry={message === lastError ? onRetry : undefined}
            />
          ))}
          {isLoading && <ThinkingIndicator compact />}
        </div>

        {composer}
      </aside>
    </>
  );
}
