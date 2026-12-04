import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { WifiOff } from "lucide-react";
import Sidebar from "./components/layout/Sidebar";
import Header from "./components/layout/Header";
import ChatMessage, { ThinkingIndicator } from "./components/chat/ChatMessage";
import ChatComposer from "./components/chat/ChatComposer";
import WelcomeScreen from "./components/chat/WelcomeScreen";
import { speakText, stopSpeaking } from "./components/chat/VoiceControls";
import HotelDetailModal from "./components/booking/HotelDetailModal";
import DestinationDetailModal from "./components/booking/DestinationDetailModal";
import TripSummaryModal from "./components/booking/TripSummaryModal";
import ProfileView from "./components/profile/ProfileView";
import usePersistentState from "./hooks/usePersistentState";
import { NEW_CHAT_TITLE, chatContextWithProfile, createChat, useTravelStore } from "./store/TravelStore";
import { BackendOfflineError, checkHealth, sendChatMessage } from "./services/travelApi";
import { createId } from "./utils/format";

const STORAGE_ACTIVE = "viajaia.activeChat.v2";
const STORAGE_HANDS_FREE = "viajaia.handsFree";

export default function App() {
  const { profile, activeReservations, chats: safeChats, addChat, updateChat, deleteChat, clearChats, syncNow, syncState } = useTravelStore();
  const [activeChatId, setActiveChatId] = usePersistentState(STORAGE_ACTIVE, null);
  const [handsFree, setHandsFree] = usePersistentState(STORAGE_HANDS_FREE, false);
  const [view, setView] = useState("chat"); // "chat" | "trips"
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [backendStatus, setBackendStatus] = useState("checking");
  const [stats, setStats] = useState(null); // { destinos, hoteles } del backend
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [bellOpen, setBellOpen] = useState(false);
  const [notice, setNotice] = useState(null);
  const [openCard, setOpenCard] = useState(null);
  const [summary, setSummary] = useState(null); // { reservation, justScheduled }
  const composerRef = useRef(null);
  const scrollRef = useRef(null);

  const activeChat = useMemo(() => safeChats.find((c) => c.id === activeChatId) || safeChats[0], [safeChats, activeChatId]);

  // ---------------- Estado del backend ----------------
  const refreshHealth = useCallback(async () => {
    try {
      const health = await checkHealth();
      setBackendStatus(health.status === "ok" ? "online" : "degraded");
      if (health.datasets) setStats(health.datasets);
    } catch {
      setBackendStatus("offline");
    }
  }, []);

  // Al volver la conexión se envían los cambios que quedaron en cola.
  const syncRef = useRef(syncNow);
  syncRef.current = syncNow;
  useEffect(() => {
    if (backendStatus === "online" && syncState === "local") syncRef.current();
  }, [backendStatus, syncState]);

  useEffect(() => {
    refreshHealth();
    const intervalId = setInterval(refreshHealth, 30000);
    return () => clearInterval(intervalId);
  }, [refreshHealth]);

  useEffect(() => {
    if (view === "chat") scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
    else scrollRef.current?.scrollTo({ top: 0 });
  }, [activeChat?.messages.length, isLoading, view]);

  useEffect(() => {
    if (!notice) return undefined;
    const timeoutId = setTimeout(() => setNotice(null), 5000);
    return () => clearTimeout(timeoutId);
  }, [notice]);

  // ---------------- Envío de mensajes ----------------
  const sendMessage = useCallback(
    async (rawText, { isRetry = false } = {}) => {
      const text = rawText.trim();
      if (!text) {
        setNotice("Escribe o dicta una consulta de viaje antes de enviar.");
        return;
      }
      if (isLoading || !activeChat) return;
      const chatId = activeChat.id;
      setView("chat");
      stopSpeaking();
      setInput("");
      updateChat(chatId, (chat) => ({
        ...chat,
        title: chat.title === NEW_CHAT_TITLE ? text.slice(0, 48) : chat.title,
        messages: isRetry
          ? chat.messages.filter((m) => m.role !== "error")
          : [...chat.messages.filter((m) => m.role !== "error"), { id: createId(), role: "user", text }],
      }));
      setIsLoading(true);
      // Las preferencias de "Mis viajes" completan lo que el chat aún no sabe; lo dicho en el chat tiene prioridad.
      const context = chatContextWithProfile(profile, activeChat.context);
      try {
        const response = await sendChatMessage(text, context, chatId);
        setBackendStatus("online");
        updateChat(chatId, (chat) => ({
          ...chat,
          context: response.context,
          messages: [
            ...chat.messages,
            {
              id: createId(),
              role: "assistant",
              text: response.reply,
              cards: response.cards,
              suggestions: response.suggestions,
              meta: { intent: response.intent, intentLabel: response.intent_label, confidence: response.confidence, mode: response.mode },
            },
          ],
        }));
        if (handsFree) speakText(response.reply, { onEnd: () => composerRef.current?.startListening() });
      } catch (error) {
        if (error instanceof BackendOfflineError) setBackendStatus("offline");
        updateChat(chatId, (chat) => ({
          ...chat,
          messages: [...chat.messages, { id: createId(), role: "error", text: error.message, retryText: text }],
        }));
      } finally {
        setIsLoading(false);
      }
    },
    [activeChat, handsFree, isLoading, profile, updateChat]
  );

  // ---------------- Chats ----------------
  const goToChat = (id) => {
    setActiveChatId(id);
    setView("chat");
    setSidebarOpen(false);
  };

  const handleNewChat = () => {
    const existingEmpty = safeChats.find((c) => c.messages.length === 0);
    const chat = existingEmpty || createChat();
    if (!existingEmpty) addChat(chat);
    goToChat(chat.id);
    stopSpeaking();
    composerRef.current?.focus();
  };

  const handleDeleteChat = (chatId) => {
    deleteChat(chatId);
    if (chatId === activeChat?.id) setActiveChatId(null);
  };

  const handleClearHistory = () => {
    setActiveChatId(clearChats().id);
    setView("chat");
  };

  const openTrips = (anchor) => {
    setView("trips");
    setSidebarOpen(false);
    // Lleva directo a una sección de "Mis viajes" (por ejemplo, las preferencias).
    if (typeof anchor === "string") setTimeout(() => document.getElementById(anchor)?.scrollIntoView({ behavior: "smooth", block: "start" }), 350);
  };

  const showSummary = (reservation, justScheduled = false) => setSummary({ reservation, justScheduled });

  const messages = activeChat?.messages || [];
  const lastError = messages[messages.length - 1]?.role === "error" ? messages[messages.length - 1] : null;

  return (
    <div className="flex h-full overflow-hidden bg-white">
      <Sidebar
        chats={safeChats}
        activeChatId={activeChat?.id}
        view={view}
        tripsCount={activeReservations.length}
        onSelectChat={goToChat}
        onNewChat={handleNewChat}
        onDeleteChat={handleDeleteChat}
        onClearHistory={handleClearHistory}
        onOpenTrips={openTrips}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <main className="flex min-w-0 flex-1 flex-col">
        <Header
          title={view === "trips" ? "Mis viajes" : activeChat?.title || NEW_CHAT_TITLE}
          context={view === "chat" ? chatContextWithProfile(profile, activeChat?.context) : null}
          status={backendStatus}
          onRefresh={refreshHealth}
          onMenu={() => setSidebarOpen(true)}
          onOpenTrips={openTrips}
          bellOpen={bellOpen}
          onBellChange={setBellOpen}
          onScheduled={(reservation) => showSummary(reservation, true)}
          onShowSummary={(reservation) => showSummary(reservation)}
        />

        {backendStatus === "offline" && view === "chat" && (
          <div className="mx-4 mt-3 flex items-start gap-2 rounded-2xl bg-rose-50 px-4 py-3 text-xs text-rose-800 ring-1 ring-rose-100 sm:mx-6">
            <WifiOff className="mt-0.5 h-4 w-4 flex-none" />
            <p>
              El backend no responde. Enciéndelo desde la raíz con{" "}
              <code className="rounded bg-rose-100 px-1.5 py-0.5 font-mono">uvicorn src.backend.main:app --port 8000</code> y vuelve a intentar.
            </p>
          </div>
        )}

        <div ref={scrollRef} className="scroll-soft flex-1 overflow-y-auto px-4 sm:px-6">
          {view === "trips" ? (
            <ProfileView
              chats={safeChats}
              onShowSummary={showSummary}
              onAsk={sendMessage}
              onResumeChat={goToChat}
            />
          ) : messages.length === 0 ? (
            <WelcomeScreen
              onPick={(text) => sendMessage(text)}
              name={profile.nombre}
              preferencias={profile.preferencias}
              stats={stats}
              onEditPreferences={() => openTrips("preferencias")}
            />
          ) : (
            <div className="mx-auto max-w-6xl space-y-8 py-6">
              {messages.map((message, index) => (
                <ChatMessage
                  key={message.id}
                  message={message}
                  isLast={index === messages.length - 1}
                  onSuggestion={(text) => sendMessage(text)}
                  onOpenCard={setOpenCard}
                  onRetry={message === lastError ? () => sendMessage(message.retryText, { isRetry: true }) : undefined}
                />
              ))}
              {isLoading && <ThinkingIndicator />}
            </div>
          )}
        </div>

        {view === "chat" && (
          <ChatComposer
            ref={composerRef}
            value={input}
            onChange={setInput}
            onSend={sendMessage}
            isLoading={isLoading}
            handsFree={handsFree}
            onToggleHandsFree={() => setHandsFree((v) => !v)}
            notice={notice}
            onNotice={setNotice}
          />
        )}
      </main>

      {openCard?.type === "hotel" && (
        <HotelDetailModal
          card={openCard}
          chatId={activeChat?.id}
          onClose={() => setOpenCard(null)}
          onOpenNotifications={() => {
            setOpenCard(null);
            setBellOpen(true);
          }}
        />
      )}
      {openCard?.type === "destino" && <DestinationDetailModal card={openCard} onClose={() => setOpenCard(null)} onAsk={sendMessage} />}
      {summary && (
        <TripSummaryModal
          reservation={summary.reservation}
          justScheduled={summary.justScheduled}
          onClose={() => setSummary(null)}
          onGoToTrips={
            view === "trips"
              ? undefined
              : () => {
                  setSummary(null);
                  openTrips();
                }
          }
        />
      )}
    </div>
  );
}
