import { useState } from "react";

export function useHistory(
  token: string | null,               // null pour un invité
  setToken: (t: string | null) => void,
) {
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  // fetch avec le jeton ; s'il a expiré, on le renouvelle et on réessaie
  async function authFetch(url: string, init: RequestInit = {}) {
    const call = (t: string | null) => {
      const headers = new Headers(init.headers);
      if (t) headers.set("Authorization", `Bearer ${t}`);
      return fetch(url, { ...init, headers });
    };
    const response = await call(token);
    if (response.status !== 401 || !token) return response;

    const renewed = await fetch("/api/auth/refresh", { method: "POST" });
    if (!renewed.ok) {
      setToken(null);
      return call(null);              // on continue en invité
    }
    const data = await renewed.json();
    setToken(data.access_token);
    return call(data.access_token);
  }

  async function sendChat(body: object) {
    const response = await authFetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...body, conversation_id: token ? conversationId : null }),
    });
    if (!response.ok) throw new Error(`Erreur ${response.status}`);
    const data = await response.json();
    if (data.conversation_id) {
      setConversationId(data.conversation_id);
      setRefreshKey((k) => k + 1);
    }
    return data;
  }

  async function openConversation(id: string) {
    const response = await authFetch(`/api/conversations/${id}`);
    if (!response.ok) return null;
    const data = await response.json();
    setConversationId(id);
    return data.messages as {
      sender_type: "USER" | "AGENT";
      content: string;
      places: unknown[];
    }[];
  }

  const resetConversation = () => setConversationId(null);

  return { conversationId, refreshKey, sendChat, openConversation, resetConversation };
}
