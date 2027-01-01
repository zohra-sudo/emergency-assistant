
import type { Geo } from "../hooks/useGeolocation";

type LocationShareProps = {
  geo: Geo;
  locate: () => void;
  clearLocation: () => void;
  onLocationChange?: (latitude: number, longitude: number) => void;
};

export default function LocationShare({
  geo,
  locate,
  clearLocation,
  onLocationChange,
}: LocationShareProps) {
  const handleShare = () => {
    locate();
  };

  return (
    <div className="location-share">
      {geo.state === "idle" && (
        <div>
          <span>Position non partagée</span>
          <button type="button" onClick={handleShare}>
            Partager ma localisation
          </button>
        </div>
      )}

      {geo.state === "pending" && (
        <p>Recherche de votre position...</p>
      )}

      {geo.state === "denied" && (
        <div>
          <p>{geo.error ?? "Position indisponible."}</p>
          <button type="button" onClick={locate}>
            Réessayer
          </button>
        </div>
      )}

      {geo.state === "ok" && (
        <div>
          <p>Localisation partagée</p>
          <p dir="ltr">
            Latitude : {geo.lat.toFixed(5)}
            <br />
            Longitude : {geo.lng.toFixed(5)}
          </p>
          <small>Précision : ± {Math.round(geo.acc)} m</small>

          <button
            type="button"
            onClick={() => onLocationChange?.(geo.lat, geo.lng)}
          >
            Confirmer la localisation
          </button>

          <button type="button" onClick={clearLocation}>
            Retirer ma localisation
          </button>
        </div>
      )}
    </div>
  );
}
