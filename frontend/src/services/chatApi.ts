
export type ChatRequest = {
  session_id: string;
  message: string;
  latitude: number | null;
  longitude: number | null;
};

export type ChatResponse = {
  reply: string;
  banner: string | null;
  speak_text: string;
  intent: string;
  scenario: string;
  language: string;
};

export async function sendChatMessage(
  sessionId: string,
  message: string,
  latitude: number | null,
  longitude: number | null
): Promise<ChatResponse> {
  const payload: ChatRequest = {
    session_id: sessionId,
    message,
    latitude,
    longitude,
  };

  const response = await fetch("/modules/chat", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(`Erreur API : ${response.status}`);
  }

  return response.json();
}
