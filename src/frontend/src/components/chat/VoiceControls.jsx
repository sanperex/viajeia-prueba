import { useCallback, useEffect, useImperativeHandle, useRef, useState, forwardRef } from "react";
import { Mic, Square, Volume2, VolumeX } from "lucide-react";

const SpeechRecognitionApi =
  typeof window !== "undefined" ? window.SpeechRecognition || window.webkitSpeechRecognition : null;
const BAR_COUNT = 24;

const VOICE_ERRORS = {
  "not-allowed": "Permiso de micrófono denegado. Actívalo en el navegador o escribe tu consulta.",
  "service-not-allowed": "El navegador bloqueó el reconocimiento de voz. Escribe tu consulta.",
  "no-speech": "No escuché nada. Intenta hablar más cerca del micrófono.",
  "audio-capture": "No encontré un micrófono disponible.",
  network: "El reconocimiento de voz necesita conexión a internet.",
};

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

  const startVisualizer = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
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
      // Sin visualizador (permiso o hardware): el dictado sigue funcionando si es posible.
    }
  }, []);

  const stopListening = useCallback(() => {
    recognitionRef.current?.stop();
  }, []);

  const startListening = useCallback(() => {
    if (!SpeechRecognitionApi) {
      onError?.("Tu navegador no soporta dictado por voz. Prueba con Chrome o Edge, o escribe tu consulta.");
      return;
    }
    if (recognitionRef.current || disabled) return;
    const recognition = new SpeechRecognitionApi();
    recognition.lang = "es-CO";
    recognition.interimResults = true;
    recognition.continuous = false;
    recognition.maxAlternatives = 1;
    finalTextRef.current = "";

    recognition.onstart = () => {
      setIsListening(true);
      stopSpeaking();
      startVisualizer();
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
      if (event.error !== "aborted") onError?.(VOICE_ERRORS[event.error] || "No pude entender el audio. Intenta de nuevo.");
    };
    recognition.onend = () => {
      setIsListening(false);
      stopVisualizer();
      recognitionRef.current = null;
      const text = finalTextRef.current.trim();
      if (text) onFinalTranscript?.(text);
    };
    recognitionRef.current = recognition;
    try {
      recognition.start();
    } catch {
      recognitionRef.current = null;
    }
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
