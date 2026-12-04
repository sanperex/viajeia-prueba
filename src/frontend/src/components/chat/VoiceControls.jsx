import { useCallback, useEffect, useImperativeHandle, useRef, useState, forwardRef } from "react";
import { Mic, Square, Volume2, VolumeX } from "lucide-react";

const SpeechRecognitionApi =
  typeof window !== "undefined" ? window.SpeechRecognition || window.webkitSpeechRecognition : null;
const BAR_COUNT = 14;
const LANGS = ["es-CO", "es-419", "es-ES"]; // si un idioma no está disponible se prueba el siguiente

const VOICE_ERRORS = {
  "not-allowed": "Permiso de micrófono denegado. Toca el candado junto a la dirección, permite el micrófono y recarga.",
  "service-not-allowed": "El navegador bloqueó el dictado. Usa Chrome o Edge, o escribe tu consulta.",
  "no-speech": "No escuché nada. Habla apenas aparezcan las barras y más cerca del micrófono.",
  "audio-capture": "No encontré un micrófono. Revisa que esté conectado y elegido en Windows.",
  network:
    "El dictado usa el servicio de voz del navegador y no respondió. Revisa tu internet; en Brave, Opera o Firefox no funciona: usa Chrome o Edge.",
};

// getUserMedia falla con estos nombres; se traducen para que el usuario sepa qué hacer.
const MEDIA_ERRORS = {
  NotAllowedError: VOICE_ERRORS["not-allowed"],
  SecurityError: VOICE_ERRORS["not-allowed"],
  NotFoundError: VOICE_ERRORS["audio-capture"],
  NotReadableError: "El micrófono está ocupado por otra app (Zoom, Teams, Discord…). Ciérrala y vuelve a intentar.",
};

/** Navegadores que exponen la API de dictado pero no la hacen funcionar. */
function unsupportedBrowserReason() {
  if (!SpeechRecognitionApi) return "Tu navegador no soporta dictado por voz. Usa Chrome o Edge, o escribe tu consulta.";
  const ua = navigator.userAgent || "";
  if (navigator.brave || / OPR\//.test(ua) || /Electron\/| Claude\//.test(ua)) {
    return "Este navegador no trae el servicio de dictado. Abre la app en Chrome o Edge para usar el micrófono.";
  }
  if (!window.isSecureContext) {
    return "El micrófono solo funciona en http://localhost o con https. Abre la app desde localhost.";
  }
  return null;
}

/** Lee un texto en voz alta en español de Colombia (Text-to-Speech). */
export function speakText(text, { onEnd } = {}) {
  if (!("speechSynthesis" in window) || !text) {
    onEnd?.();
    return;
  }
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text.replace(/\$/g, "").replace(/COP/g, "pesos"));
  const voices = window.speechSynthesis.getVoices();
  utterance.voice =
    voices.find((voice) => voice.lang === "es-CO") ||
    voices.find((voice) => voice.lang?.startsWith("es-US") || voice.lang?.startsWith("es-MX")) ||
    voices.find((voice) => voice.lang?.startsWith("es")) ||
    null;
  utterance.lang = "es-CO";
  utterance.rate = 1.02;
  utterance.onend = () => onEnd?.();
  utterance.onerror = () => onEnd?.();
  window.speechSynthesis.speak(utterance);
}

export function stopSpeaking() {
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();
}

/**
 * Controles de voz: dictado (Web Speech API es-CO) con onda de audio en tiempo real
 * (Web Audio API, sin grabar ni guardar audio) y botón de modo manos libres (TTS).
 */
const VoiceControls = forwardRef(function VoiceControls(
  { onTranscript, onFinalTranscript, onError, handsFree, onToggleHandsFree, disabled },
  ref
) {
  const [isListening, setIsListening] = useState(false);
  const [levels, setLevels] = useState(() => Array(BAR_COUNT).fill(0.08));
  const recognitionRef = useRef(null);
  const audioRef = useRef({ stream: null, context: null, frame: null });
  const finalTextRef = useRef("");

  const stopVisualizer = useCallback(() => {
    const audio = audioRef.current;
    if (audio.frame) cancelAnimationFrame(audio.frame);
    audio.stream?.getTracks().forEach((track) => track.stop());
    audio.context?.close().catch(() => {});
    audioRef.current = { stream: null, context: null, frame: null };
    setLevels(Array(BAR_COUNT).fill(0.08));
  }, []);

  /** Dibuja la onda con un stream ya abierto (no pide permiso otra vez). */
  const startVisualizer = useCallback((stream) => {
    try {
      const context = new (window.AudioContext || window.webkitAudioContext)();
      const analyser = context.createAnalyser();
      analyser.fftSize = 128;
      context.createMediaStreamSource(stream).connect(analyser);
      const data = new Uint8Array(analyser.frequencyBinCount);
      const tick = () => {
        analyser.getByteFrequencyData(data);
        const step = Math.floor(data.length / BAR_COUNT) || 1;
        setLevels(Array.from({ length: BAR_COUNT }, (_, i) => Math.max(0.08, data[i * step] / 255)));
        audioRef.current.frame = requestAnimationFrame(tick);
      };
      audioRef.current = { stream, context, frame: requestAnimationFrame(tick) };
    } catch {
      // Sin visualizador: el dictado sigue funcionando.
      audioRef.current = { stream, context: null, frame: null };
    }
  }, []);

  const stopListening = useCallback(() => {
    recognitionRef.current?.stop();
  }, []);

  const startListening = useCallback(async () => {
    if (recognitionRef.current || disabled) return;
    const reason = unsupportedBrowserReason();
    if (reason) {
      onError?.(reason);
      return;
    }
    // 1) Pedir el micrófono primero: así el permiso sale una sola vez y los errores son claros.
    let stream = null;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (error) {
      onError?.(MEDIA_ERRORS[error?.name] || "No pude abrir el micrófono. Revisa el permiso del navegador.");
      return;
    }
    // 2) Dictado con la API del navegador; si el idioma no está, se prueba el siguiente.
    const run = (langIndex) => {
      const recognition = new SpeechRecognitionApi();
      recognition.lang = LANGS[langIndex];
      recognition.interimResults = true;
      recognition.continuous = false;
      recognition.maxAlternatives = 1;
      finalTextRef.current = "";
      let retrying = false;

      recognition.onstart = () => {
        setIsListening(true);
        stopSpeaking();
        if (!audioRef.current.stream) startVisualizer(stream);
      };
      recognition.onresult = (event) => {
        let interim = "";
        for (let i = event.resultIndex; i < event.results.length; i += 1) {
          const transcript = event.results[i][0].transcript;
          if (event.results[i].isFinal) finalTextRef.current += transcript;
          else interim += transcript;
        }
        onTranscript?.((finalTextRef.current + " " + interim).trim());
      };
      recognition.onerror = (event) => {
        if (event.error === "language-not-supported" && langIndex + 1 < LANGS.length) {
          retrying = true;
          return;
        }
        if (event.error !== "aborted") onError?.(VOICE_ERRORS[event.error] || "No pude entender el audio. Intenta de nuevo.");
      };
      recognition.onend = () => {
        recognitionRef.current = null;
        if (retrying) {
          run(langIndex + 1);
          return;
        }
        setIsListening(false);
        stream.getTracks().forEach((track) => track.stop()); // por si terminó antes de arrancar la onda
        stopVisualizer();
        const text = finalTextRef.current.trim();
        if (text) onFinalTranscript?.(text);
      };
      recognitionRef.current = recognition;
      try {
        recognition.start();
      } catch {
        recognitionRef.current = null;
        setIsListening(false);
        stream.getTracks().forEach((track) => track.stop());
        stopVisualizer();
        onError?.("No pude iniciar el dictado. Recarga la página e intenta de nuevo.");
      }
    };
    run(0);
  }, [disabled, onError, onFinalTranscript, onTranscript, startVisualizer, stopVisualizer]);

  useImperativeHandle(ref, () => ({ startListening, stopListening }), [startListening, stopListening]);

  useEffect(() => () => {
    recognitionRef.current?.abort();
    stopVisualizer();
  }, [stopVisualizer]);

  return (
    <div className="flex items-center gap-1.5">
      {isListening && (
        <div className="hidden h-9 items-center gap-[3px] rounded-full bg-cielo-50 px-3 sm:flex" aria-hidden="true">
          {levels.map((level, i) => (
            <span
              key={i}
              className="w-[3px] rounded-full bg-gradient-to-t from-cielo-500 to-menta-400 transition-[height] duration-75"
              style={{ height: `${Math.round(6 + level * 24)}px` }}
            />
          ))}
        </div>
      )}
      <button
        type="button"
        onClick={onToggleHandsFree}
        className={`icon-btn ${handsFree ? "bg-durazno-100 text-durazno-800" : ""}`}
        aria-pressed={handsFree}
        aria-label={handsFree ? "Desactivar modo manos libres" : "Activar modo manos libres (respuestas por voz)"}
        title={handsFree ? "Manos libres activo" : "Modo manos libres"}
      >
        {handsFree ? <Volume2 className="h-5 w-5" /> : <VolumeX className="h-5 w-5" />}
      </button>
      <button
        type="button"
        onClick={isListening ? stopListening : startListening}
        disabled={disabled}
        className={`relative inline-flex h-11 w-11 items-center justify-center rounded-2xl text-white shadow-lg transition disabled:opacity-50 ${
          isListening ? "bg-rose-500 hover:bg-rose-600" : "bg-menta-600 hover:bg-menta-700"
        }`}
        aria-label={isListening ? "Detener dictado" : "Dictar por voz"}
        title={isListening ? "Detener" : "Hablar (es-CO)"}
      >
        {isListening && <span className="absolute inset-0 rounded-2xl bg-rose-400 animate-pulse-ring" />}
        {isListening ? <Square className="relative h-4 w-4 fill-current" /> : <Mic className="h-5 w-5" />}
      </button>
    </div>
  );
});

export default VoiceControls;
