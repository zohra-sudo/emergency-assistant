
export interface Place {
  name: string;
  latitude: number;
  longitude: number;
  address?: string | null;
  distance_km?: number | null;
  map_url?: string | null;
  phone?: string | null;
  opening_hours?: string | null;
}

interface NearbyPlacesProps {
  places: Place[];
}

export default function NearbyPlaces({ places }: NearbyPlacesProps) {
  if (!places || places.length === 0) {
    return null;
  }

  return (
    <div className="nearby-places">
      <h3>Établissements à proximité</h3>

      <div className="nearby-places-list">
        {places.map((place, index) => (
          <article
            className="nearby-place-card"
            key={`${place.latitude}-${place.longitude}-${index}`}
          >
            <h4>{place.name}</h4>

            <p>
              <strong>Adresse :</strong>{" "}
              {place.address || "Adresse non disponible"}
            </p>

            {place.distance_km != null && (
              <p>
                <strong>Distance :</strong>{" "}
                {place.distance_km.toFixed(2)} km (à vol d'oiseau)
              </p>
            )}

            {place.phone && (
              <p>
                <strong>Téléphone :</strong> {place.phone}
              </p>
            )}

            {place.opening_hours && (
              <p>
                <strong>Horaires :</strong> {place.opening_hours}
              </p>
            )}

            {place.map_url && (
              <a
                href={place.map_url}
                target="_blank"
                rel="noopener noreferrer"
              >
                Voir sur OpenStreetMap ↗
              </a>
            )}
          </article>
        ))}
      </div>
    </div>
  );
}
