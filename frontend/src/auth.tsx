import { createContext, ReactNode, useContext, useEffect, useState } from "react";

export type User = { id: string; email: string; full_name: string; role: string };
type AuthOut = { access_token: string; user: User };

// Le jeton d'accès vit UNIQUEMENT en mémoire (jamais dans localStorage : protège contre le vol par XSS).
// La session longue est portée par un cookie httpOnly que le navigateur envoie tout seul à /api/auth.
let accessToken: string | null = null;
let refreshing: Promise<AuthOut | null> | null = null;

function refreshSession(): Promise<AuthOut | null> {
  // Une seule requête de refresh à la fois, même si plusieurs parties de l'app la demandent
  if (!refreshing) {
    refreshing = fetch("/api/auth/refresh", { method: "POST" })
      .then(async (r) => {
        if (!r.ok) return null;
        const d: AuthOut = await r.json();
        accessToken = d.access_token;
        return d;
      })
      .catch(() => null)
      .finally(() => {
        refreshing = null;
      });
  }
  return refreshing;
}

/** fetch avec le jeton ; si le jeton a expiré (401), on le renouvelle puis on réessaie une fois. */
export async function apiFetch(input: string, init: RequestInit = {}): Promise<Response> {
  const build = (): RequestInit => {
    const headers = new Headers(init.headers);
    if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
    return { ...init, headers };
  };
  let res = await fetch(input, build());
  if (res.status === 401 && accessToken) {
    if (await refreshSession()) res = await fetch(input, build());
  }
  return res;
}

async function authCall(path: string, body: unknown): Promise<AuthOut> {
  const r = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) {
    throw new Error(typeof data.detail === "string" ? data.detail : "Vérifiez les informations saisies.");
  }
  accessToken = (data as AuthOut).access_token;
  return data as AuthOut;
}

type Ctx = {
  user: User | null;
  loading: boolean;
  guest: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (fullName: string, email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  continueAsGuest: () => void;
  leaveGuest: () => void;
};

const AuthContext = createContext<Ctx | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [guest, setGuest] = useState(false);

  // Au chargement de la page : si le cookie de session est valide, l'utilisateur est reconnecté sans rien saisir
  useEffect(() => {
    refreshSession().then((d) => {
      setUser(d?.user ?? null);
      setLoading(false);
    });
  }, []);

  // Renouvelle le jeton d'accès avant son expiration (15 min) tant que l'utilisateur est connecté
  useEffect(() => {
    if (!user) return;
    const renew = () =>
      refreshSession().then((d) => {
        if (!d) setUser(null); // session révoquée ou expirée côté serveur
      });
    const id = setInterval(renew, 10 * 60 * 1000);
    const onVisible = () => document.visibilityState === "visible" && renew();
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      clearInterval(id);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [user]);

  const value: Ctx = {
    user,
    loading,
    guest,
    login: async (email, password) => setUser((await authCall("/api/auth/login", { email, password })).user),
    register: async (full_name, email, password) =>
      setUser((await authCall("/api/auth/register", { full_name, email, password })).user),
    logout: async () => {
      await fetch("/api/auth/logout", { method: "POST" }).catch(() => undefined);
      accessToken = null;
      setUser(null);
      setGuest(false);
    },
    continueAsGuest: () => setGuest(true),
    leaveGuest: () => setGuest(false),
  };
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): Ctx {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth doit être utilisé dans <AuthProvider>");
  return ctx;
}
