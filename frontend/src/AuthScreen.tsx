import { useState } from "react";
import { useAuth } from "./auth";

type Props = { initialMode?: "login" | "register"; onBack?: () => void };

export default function AuthScreen({ initialMode = "login", onBack }: Props) {
  const { login, register, continueAsGuest } = useAuth();
  const [mode, setMode] = useState<"login" | "register">(initialMode);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (mode === "login") await login(email, password);
      else await register(name, email, password);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Une erreur est survenue.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth">
      {/* Les numéros d'urgence restent accessibles même sans compte */}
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

      <div className="auth-body">
        {onBack && (
          <button type="button" className="switch back" onClick={onBack}>
            ← Retour à l'accueil
          </button>
        )}
        <h1>{mode === "login" ? "Connexion" : "Créer un compte"}</h1>
        <p className="sub">
          {mode === "login"
            ? "Connectez-vous une seule fois : votre session reste ouverte sur cet appareil."
            : "Votre session s'ouvrira automatiquement après l'inscription."}
        </p>

        <form onSubmit={submit}>
          {mode === "register" && (
            <label>
              Nom complet
              <input value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" required minLength={2} />
            </label>
          )}
          <label>
            E-mail
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" required />
          </label>
          <label>
            Mot de passe
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete={mode === "login" ? "current-password" : "new-password"}
              required
              minLength={mode === "register" ? 8 : 1}
            />
          </label>
          {mode === "register" && <small>Au moins 8 caractères.</small>}
          {error && <p className="error" role="alert">{error}</p>}
          <button className="primary" type="submit" disabled={busy}>
            {busy ? "Un instant…" : mode === "login" ? "Se connecter" : "Créer mon compte"}
          </button>
          <button
            type="button"
            className="switch"
            onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(""); }}
          >
            {mode === "login" ? "Pas de compte ? S'inscrire" : "Déjà un compte ? Se connecter"}
          </button>
        </form>

        <button className="guest" onClick={continueAsGuest}>
          Urgence : continuer sans compte
        </button>
      </div>
    </div>
  );
}
