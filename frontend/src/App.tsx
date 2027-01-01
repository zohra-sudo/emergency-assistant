import { useEffect, useRef, useState } from "react";

import { apiFetch, useAuth } from "./auth";
import NearbyPlaces from "./components/NearbyPlaces";
import Sidebar from "./components/Sidebar";

type Status = "idle" | "listening" | "thinking" | "speaking";
type Msg = {
  id: number;
  role: "user" | "bot" | "alert";
  text: string;
  tag?: string;
  places?: Place[];
};
type Geo = { state: "pending" } | { state: "denied" } | { state: "ok"; lat: number; lng: number; acc: number };
type Place = {
  name: string;
  latitude: number;
  longitude: number;
  address?: string | null;
  distance_km?: number | null;
  map_url?: string | null;
  phone?: string | null;
  opening_hours?: string | null;
};
type ChatRes = {
  reply: string;
  banner: string | null;
  speak_text: string;
  intent: string;
  scenario: string;
  language: string;
  places?: Place[];
  conversation_id?: string | null;
};
type StoredMsg = {
  sender_type: "USER" | "AGENT";
  content: string;
  places?: Place[];
};

const SCENARIOS: Record<string, string> = {
  arret_cardiaque: "Arrêt cardiaque",
  etouffement: "Étouffement",
  hemorragie: "Hémorragie",
  brulure: "Brûlure",
  inconscience: "Inconscience",
  avc: "Suspicion d'AVC",
};

const QUICK = [
  { label: "Ne respire plus", text: "Quelqu'un ne respire plus et ne réagit pas" },
  { label: "S'étouffe", text: "Quelqu'un s'étouffe et n'arrive plus à parler" },
  { label: "Saigne beaucoup", text: "Quelqu'un saigne beaucoup" },
  { label: "Brûlure", text: "Quelqu'un s'est gravement brûlé" },
  { label: "Inconscient", text: "Quelqu'un est inconscient" },
  { label: "Visage qui tombe", text: "Le visage de la personne tombe d'un côté et elle parle mal" },
];

const STATUS_LABEL: Record<Status, string> = {
  idle: "Touchez le micro et parlez",
  listening: "Je vous écoute… touchez pour envoyer",
  thinking: "Je réfléchis…",
  speaking: "Je vous réponds… touchez pour couper",
};

export default function App() {
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [status, setStatus] = useState<Status>("idle");
  const [text, setText] = useState("");
  const [autoSpeak, setAutoSpeak] = useState(true);
  const [geo, setGeo] = useState<Geo>({ state: "pending" });
  const [copied, setCopied] = useState(false);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  const { user, logout, leaveGuest } = useAuth();

  const sessionId = useRef(crypto.randomUUID?.() ?? String(Math.random()).slice(2));
  // ref : toujours à jour, même depuis l'enregistrement vocal
  const conversationRef = useRef<string | null>(null);
  const nextId = useRef(1);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const recRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const endRef = useRef<HTMLDivElement | null>(null);

  const push = (role: Msg["role"], t: string, tag?: string, places?: Place[]) =>
    setMsgs((m) => [...m, { id: nextId.current++, role, text: t, tag, places }]);

  // Géolocalisation dès l'ouverture : le témoin peut dicter ses coordonnées au SAMU
  const locate = () => {
    setGeo({ state: "pending" });
    if (!navigator.geolocation) return setGeo({ state: "denied" });
    navigator.geolocation.getCurrentPosition(
      (p) => setGeo({ state: "ok", lat: p.coords.latitude, lng: p.coords.longitude, acc: p.coords.accuracy }),
      () => setGeo({ state: "denied" }),
      { enableHighAccuracy: true, timeout: 15000 }
    );
  };
  useEffect(locate, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [msgs, status]);

  const copyCoords = async () => {
    if (geo.state !== "ok") return;
    await navigator.clipboard?.writeText(`${geo.lat.toFixed(5)}, ${geo.lng.toFixed(5)}`);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  const stopAudio = () => {
    audioRef.current?.pause();
    audioRef.current = null;
  };

  const selectConversation = (id: string | null) => {
    conversationRef.current = id;
    setConversationId(id);
  };

  const busy = status === "thinking" || status === "listening";

  const newChat = () => {
    if (busy) return;
    stopAudio();
    setStatus("idle");
    selectConversation(null);
    setMsgs([]);
  };

  const openChat = async (id: string) => {
    if (busy) return;
    stopAudio();
    setStatus("thinking");
    try {
      const r = await apiFetch(`/api/conversations/${id}`);
      if (!r.ok) throw new Error();
      const d: { messages: StoredMsg[] } = await r.json();
      selectConversation(id);
      setMsgs(
        d.messages.map((m) => ({
          id: nextId.current++,
          role: m.sender_type === "USER" ? "user" : "bot",
          text: m.content,
          places: m.places,
        }))
      );
    } catch {
      push("alert", "Impossible d'ouvrir cette conversation.");
    }
    setStatus("idle");
  };

  const handleLogout = () => {
    stopAudio();
    selectConversation(null);
    setMsgs([]);
    logout();
  };

  const speak = async (t: string) => {
    stopAudio();
    setStatus("speaking");
    try {
      const r = await apiFetch("/api/voice/tts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: t }),
      });
      if (!r.ok) throw new Error();
      const url = URL.createObjectURL(await r.blob());
      const a = new Audio(url);
      audioRef.current = a;
      a.onended = a.onerror = () => {
        URL.revokeObjectURL(url);
        setStatus("idle");
      };
      await a.play();
    } catch {
      setStatus("idle");
    }
  };

  const send = async (raw: string, spoken = false) => {
    const t = raw.trim();
    if (!t) return;
    push("user", t);
    setStatus("thinking");
    try {
      // apiFetch ajoute le jeton pour un utilisateur connecté
      const r = await apiFetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          session_id: sessionId.current,
          message: t,
          latitude: geo.state === "ok" ? geo.lat : null,
          longitude: geo.state === "ok" ? geo.lng : null,
          conversation_id: user ? conversationRef.current : null,
        }),
      });
      if (!r.ok) throw new Error();
      const d: ChatRes = await r.json();
      if (d.conversation_id) {
        selectConversation(d.conversation_id);
        setRefreshKey((k) => k + 1);
      }
      if (d.banner) push("alert", d.banner);
      push("bot", d.reply, SCENARIOS[d.scenario], d.places ?? []);
      if (spoken || autoSpeak) await speak(d.speak_text);
      else setStatus("idle");
    } catch {
      push("alert", "Connexion impossible. Appelez le 141 (SAMU), le 15 (Protection civile) ou le 112.");
      setStatus("idle");
    }
  };

  const toggleMic = async () => {
    if (status === "listening") return recRef.current?.stop();
    if (status === "speaking") return (stopAudio(), setStatus("idle"));
    if (status === "thinking") return;

    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      return push("alert", "Micro refusé. Autorisez-le dans le navigateur ou écrivez votre message.");
    }
    const rec = new MediaRecorder(stream);
    chunksRef.current = [];
    rec.ondataavailable = (e) => chunksRef.current.push(e.data);
    rec.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop());
      setStatus("thinking");
      const mime = rec.mimeType || "audio/webm";
      const ext = mime.includes("mp4") ? "m4a" : mime.includes("ogg") ? "ogg" : "webm";
      const form = new FormData();
      form.append("audio", new Blob(chunksRef.current, { type: mime }), `voice.${ext}`);
      try {
        const r = await apiFetch("/api/voice/stt", { method: "POST", body: form });
        if (!r.ok) throw new Error();
        const d: { text: string } = await r.json();
        if (d.text) await send(d.text, true);
        else {
          push("bot", "Je n'ai rien entendu. Touchez le micro et parlez plus près.");
          setStatus("idle");
        }
      } catch {
        push("alert", "Reconnaissance vocale indisponible. Écrivez votre message.");
        setStatus("idle");
      }
    };
    recRef.current = rec;
    rec.start();
    setStatus("listening");
  };

  const onSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const t = text;
    setText("");
    send(t);
  };

  const page = (
    <div className="app" data-status={status}>
      <header className="top">
        <div className="brand">
          <span className="brand-ar" lang="ar">نجدة</span>
          <span className="brand-fr">Najda</span>
        </div>
        <nav className="sos" aria-label="Numéros d'urgence">
          <a href="tel:141"><b>141</b><span>SAMU</span></a>
          <a href="tel:15"><b>15</b><span>Prot. civile</span></a>
          <a href="tel:112"><b>112</b><span>Mobile</span></a>
        </nav>
      </header>

      <div className="where">
        {geo.state === "pending" && <span>Recherche de votre position…</span>}
        {geo.state === "denied" && (
          <>
            <span>Position non partagée</span>
            <button onClick={locate}>Réessayer</button>
          </>
        )}
        {geo.state === "ok" && (
          <>
            <span className="coords" dir="ltr">
              {geo.lat.toFixed(5)}, {geo.lng.toFixed(5)}
            </span>
            <span className="acc">précision ± {Math.round(geo.acc)} m</span>
            <button onClick={locate}>Actualiser ma position</button>
            <button onClick={copyCoords}>{copied ? "Copié" : "Copier"}</button>
          </>
        )}
      </div>

      <main className="stream">
        {msgs.length === 0 && (
          <section className="welcome">
            <h1>Que se passe-t-il ?</h1>
            <p>Dites ou écrivez la situation. Je vous guide une consigne à la fois.</p>
            <div className="chips">
              {QUICK.map((q) => (
                <button key={q.label} onClick={() => send(q.text)}>{q.label}</button>
              ))}
            </div>
            <p className="legend">141 : SAMU. 15 : Protection civile. 112 : depuis un mobile.</p>
          </section>
        )}

        {msgs.map((m) => (
          <article key={m.id} className={`msg ${m.role}`}>
            {m.role === "alert" && <span className="sign" aria-hidden="true">!</span>}
            {m.tag && <span className="tag">{m.tag}</span>}
            <p dir="auto">{m.text}</p>
            {m.role === "bot" && m.places && m.places.length > 0 && (
              <NearbyPlaces places={m.places} />
            )}
          </article>
        ))}
        {status === "thinking" && <div className="typing" aria-label="Najda réfléchit"><i /><i /><i /></div>}
        <div ref={endRef} />
      </main>

      <footer className="dock">
        <div className="mic-zone">
          <button
            className="orb"
            onClick={toggleMic}
            aria-label={STATUS_LABEL[status]}
            disabled={status === "thinking"}
          >
            <span className="ring r1" />
            <span className="ring r2" />
            {status === "listening" || status === "speaking" ? (
              <svg viewBox="0 0 24 24" width="34" height="34"><rect x="6" y="6" width="12" height="12" rx="2.5" fill="currentColor" /></svg>
            ) : (
              <svg viewBox="0 0 24 24" width="34" height="34" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
                <rect x="9" y="3" width="6" height="11" rx="3" fill="currentColor" />
                <path d="M5 11a7 7 0 0 0 14 0M12 18v3" />
              </svg>
            )}
          </button>
          <p className="state" aria-live="polite">{STATUS_LABEL[status]}</p>
        </div>

        <form className="write" onSubmit={onSubmit}>
          <input
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Ou écrivez ici…"
            dir="auto"
            aria-label="Votre message"
          />
          <button type="submit" disabled={!text.trim() || status === "thinking"}>Envoyer</button>
        </form>

        <label className="toggle">
          <input type="checkbox" checked={autoSpeak} onChange={(e) => setAutoSpeak(e.target.checked)} />
          Lire les réponses à voix haute
        </label>

        <div className="account">
          {user ? (
            <>
              <span>{user.full_name}</span>
              <button onClick={handleLogout}>Se déconnecter</button>
            </>
          ) : (
            <>
              <span>Mode sans compte</span>
              <button onClick={leaveGuest}>Se connecter</button>
            </>
          )}
        </div>
      </footer>
    </div>
  );

  // Les invités gardent la page actuelle, sans barre latérale
  if (!user) return page;

  return (
    <div className="layout">
      <Sidebar activeId={conversationId} refreshKey={refreshKey} onSelect={openChat} onNew={newChat} />
      <div className="layout-main">{page}</div>
    </div>
  );
}