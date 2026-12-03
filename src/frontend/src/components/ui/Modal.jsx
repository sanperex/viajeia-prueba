import { useEffect, useId, useRef } from "react";
import { createPortal } from "react-dom";
import { X } from "lucide-react";

/** Modal accesible: cierra con Esc o clic afuera, bloquea el scroll y enfoca el panel. */
export default function Modal({ open, onClose, title, children, footer, size = "max-w-lg" }) {
  const titleId = useId();
  const panelRef = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    const onKey = (event) => event.key === "Escape" && onClose();
    const previousOverflow = document.body.style.overflow;
    const previousFocus = document.activeElement;
    document.body.style.overflow = "hidden";
    document.addEventListener("keydown", onKey);
    panelRef.current?.focus();
    return () => {
      document.body.style.overflow = previousOverflow;
      document.removeEventListener("keydown", onKey);
      previousFocus?.focus?.();
    };
  }, [open, onClose]);

  if (!open) return null;
  return createPortal(
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-pizarra-900/30 p-0 backdrop-blur-sm sm:items-center sm:p-6" onMouseDown={onClose}>
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        tabIndex={-1}
        onMouseDown={(event) => event.stopPropagation()}
        className={`flex max-h-[92vh] w-full ${size} flex-col overflow-hidden rounded-t-3xl bg-white shadow-lift animate-pop focus:outline-none sm:rounded-3xl`}
      >
        <header className="flex items-center justify-between gap-3 border-b border-pizarra-100 px-6 py-4">
          <h2 id={titleId} className="font-display text-lg font-semibold text-pizarra-800">{title}</h2>
          <button type="button" onClick={onClose} className="icon-btn -mr-2" aria-label="Cerrar">
            <X className="h-5 w-5" />
          </button>
        </header>
        <div className="scroll-soft flex-1 overflow-y-auto">{children}</div>
        {footer && <footer className="flex flex-col-reverse gap-3 border-t border-pizarra-100 bg-white px-6 py-4 sm:flex-row sm:justify-end">{footer}</footer>}
      </div>
    </div>,
    document.body
  );
}
