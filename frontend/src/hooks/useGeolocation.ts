
import { useCallback, useState } from "react";

export type Geo =
  | { state: "idle" }
  | { state: "pending" }
  | { state: "denied"; error?: string }
  | { state: "ok"; lat: number; lng: number; acc: number };

export function useGeolocation() {
  const [geo, setGeo] = useState<Geo>({ state: "idle" });

  const locate = useCallback(() => {
    setGeo({ state: "pending" });

    if (!navigator.geolocation) {
      setGeo({
        state: "denied",
        error: "La géolocalisation n'est pas disponible.",
      });
      return;
    }

    navigator.geolocation.getCurrentPosition(
      (position) => {
        setGeo({
          state: "ok",
          lat: position.coords.latitude,
          lng: position.coords.longitude,
          acc: position.coords.accuracy,
        });
      },
      (error) => {
        setGeo({
          state: "denied",
          error:
            error.code === error.PERMISSION_DENIED
              ? "Autorisation de localisation refusée."
              : "Impossible de récupérer votre position.",
        });
      },
      {
        enableHighAccuracy: true,
        timeout: 15000,
        maximumAge: 0,
      }
    );
  }, []);

  const clearLocation = useCallback(() => {
    setGeo({ state: "idle" });
  }, []);

  return { geo, locate, clearLocation };
}
