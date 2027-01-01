
import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import AuthScreen from "./AuthScreen";
import Landing from "./Landing";
import { AuthProvider, useAuth } from "./auth";
import "./styles.css";
import "./auth.css";
import "./landing.css";

// Parcours : chargement, puis (si non connecté) accueil, puis connexion ou inscription, puis application.
// Un utilisateur dont la session est encore ouverte arrive directement dans l'application.
function Root() {
  const { user, loading, guest, continueAsGuest } = useAuth();
  const [view, setView] = useState<"landing" | "login" | "register">("landing");

  // Après une déconnexion, on revient à l'accueil
  useEffect(() => {
    if (!user && !guest) setView("landing");
  }, [user, guest]);

  if (loading) return <div className="splash">Najda</div>;
  if (user || guest) return <App />;
  if (view === "landing") {
    return (
      <Landing
        onLogin={() => setView("login")}
        onRegister={() => setView("register")}
        onGuest={continueAsGuest}
      />
    );
  }
  return <AuthScreen initialMode={view} onBack={() => setView("landing")} />;
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <AuthProvider>
      <Root />
    </AuthProvider>

  </StrictMode>
);
