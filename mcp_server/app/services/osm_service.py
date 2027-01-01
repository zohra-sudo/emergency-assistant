
import os
import httpx
import math
from app.schemas.location import Place, PlaceSearchResponse

# Adresse de l'API Nominatim
BASE_URL = os.getenv(
    "NOMINATIM_BASE_URL",
    "https://nominatim.openstreetmap.org"
)

# Identification obligatoire du client HTTP
USER_AGENT = os.getenv(
    "NOMINATIM_USER_AGENT",
    "EmergencyMappingProject/1.0 (contact: YOUR_EMAIL)"
)
OVERPASS_URL = os.getenv(
    "OVERPASS_URL",
    "https://overpass-api.de/api/interpreter"
)

# Only allow these categories to avoid arbitrary Overpass queries.
NEARBY_CATEGORIES = {
    "hospital": ("amenity", "hospital"),
    "clinic": ("amenity", "clinic"),
    "pharmacy": ("amenity", "pharmacy"),
    "fire_station": ("amenity", "fire_station"),
    "police": ("amenity", "police"),
    "ambulance_station": ("amenity", "ambulance_station"),
}


class OSMServiceError(Exception):
    """Erreur liée au service OpenStreetMap."""
    pass


async def search_place(query: str, limit: int = 5) -> dict:
    """
    Recherche un lieu par son nom ou son adresse
    en utilisant l'API Nominatim.
    """

    # 1. Validation des paramètres
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Le nom du lieu ne peut pas être vide.")

    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ValueError("La limite doit être un entier.")

    if not 1 <= limit <= 10:
        raise ValueError("La limite doit être comprise entre 1 et 10.")

    # 2. Préparation des paramètres HTTP
    params = {
        "q": query.strip(),
        "format": "jsonv2",
        "addressdetails": 1,
        "limit": limit
    }

    headers = {
        "User-Agent": USER_AGENT
    }

    # 3. Envoi de la requête à Nominatim
    try:
        async with httpx.AsyncClient(
            timeout=15.0,
            headers=headers
        ) as client:

            response = await client.get(
                f"{BASE_URL}/search",
                params=params
            )

            response.raise_for_status()

            data = response.json()

    except httpx.HTTPStatusError as error:
        status = error.response.status_code

        raise OSMServiceError(
            f"Nominatim a retourné une erreur HTTP : {status}"
        ) from error

    except httpx.RequestError as error:
        raise OSMServiceError(
            "Impossible de communiquer avec Nominatim."
        ) from error

    except ValueError as error:
        raise OSMServiceError(
            "La réponse de Nominatim n'est pas un JSON valide."
        ) from error

    # 4. Traitement et normalisation des résultats
    places = []

    for item in data:
        places.append({
            "name": item.get("name") or item.get("display_name"),
            "address": item.get("display_name"),
            "latitude": float(item["lat"]),
            "longitude": float(item["lon"]),
            "osm_type": item.get("osm_type"),
            "osm_id": item.get("osm_id"),
            "category": item.get("category"),
            "type": item.get("type")
        })

    # 5. Retour des données structurées
    return PlaceSearchResponse(
        success=True,
        query=query,
        count=len(places),
        places=[
            Place(**place)
            for place in places
        ],
        provider="OpenStreetMap / Nominatim"
    ).model_dump()

async def reverse_geocode(latitude: float, longitude: float) -> dict:
    """Retrieve a place address from GPS coordinates."""

    # Validate coordinates
    if isinstance(latitude, bool) or not isinstance(latitude, (int, float)):
        raise ValueError("La latitude doit être un nombre.")

    if isinstance(longitude, bool) or not isinstance(longitude, (int, float)):
        raise ValueError("La longitude doit être un nombre.")

    if not -90 <= latitude <= 90:
        raise ValueError("La latitude doit être comprise entre -90 et 90.")

    if not -180 <= longitude <= 180:
        raise ValueError("La longitude doit être comprise entre -180 et 180.")

    params = {
        "lat": latitude,
        "lon": longitude,
        "format": "jsonv2",
        "addressdetails": 1
    }

    headers = {"User-Agent": USER_AGENT}

    try:
        async with httpx.AsyncClient(
            timeout=15.0,
            headers=headers
        ) as client:
            response = await client.get(
                f"{BASE_URL}/reverse",
                params=params
            )
            response.raise_for_status()
            data = response.json()

    except httpx.HTTPStatusError as error:
        raise OSMServiceError(
            f"Nominatim a retourné une erreur HTTP : "
            f"{error.response.status_code}"
        ) from error

    except httpx.RequestError as error:
        raise OSMServiceError(
            "Impossible de communiquer avec Nominatim."
        ) from error

    except ValueError as error:
        raise OSMServiceError(
            "La réponse de Nominatim n'est pas un JSON valide."
        ) from error

    if not isinstance(data, dict):
        raise OSMServiceError("Réponse Nominatim invalide.")

    if not data.get("display_name"):
        return {
            "success": True,
            "found": False,
            "message": "Aucun lieu trouvé pour ces coordonnées.",
            "latitude": latitude,
            "longitude": longitude,
            "provider": "OpenStreetMap / Nominatim"
        }

    return {
        "success": True,
        "found": True,
        "name": data.get("name") or data.get("display_name"),
        "address": data.get("display_name"),
        "latitude": latitude,
        "longitude": longitude,
        "osm_type": data.get("osm_type"),
        "osm_id": data.get("osm_id"),
        "category": data.get("category"),
        "type": data.get("type"),
        "provider": "OpenStreetMap / Nominatim"
    }

async def lookup_place(osm_type: str, osm_id: int) -> dict:
    """Get details of an OpenStreetMap object."""

    type_mapping = {
        "node": "N",
        "way": "W",
        "relation": "R"
    }

    if not isinstance(osm_type, str):
        raise ValueError("Le type OSM doit être une chaîne.")

    osm_type = osm_type.lower().strip()

    if osm_type not in type_mapping:
        raise ValueError("Type OSM invalide : node, way ou relation.")

    if isinstance(osm_id, bool) or not isinstance(osm_id, int):
        raise ValueError("L'identifiant OSM doit être un entier.")

    if osm_id <= 0:
        raise ValueError("L'identifiant OSM doit être positif.")

    params = {
        "osm_ids": f"{type_mapping[osm_type]}{osm_id}",
        "format": "jsonv2",
        "addressdetails": 1
    }

    headers = {"User-Agent": USER_AGENT}

    try:
        async with httpx.AsyncClient(
            timeout=15.0,
            headers=headers
        ) as client:
            response = await client.get(
                f"{BASE_URL}/lookup",
                params=params
            )
            response.raise_for_status()
            data = response.json()

    except httpx.HTTPStatusError as error:
        raise OSMServiceError(
            f"Erreur HTTP Nominatim : {error.response.status_code}"
        ) from error

    except httpx.RequestError as error:
        raise OSMServiceError(
            "Impossible de communiquer avec Nominatim."
        ) from error

    except ValueError as error:
        raise OSMServiceError(
            "Réponse JSON invalide de Nominatim."
        ) from error

    if not isinstance(data, list):
        raise OSMServiceError("Réponse Nominatim invalide.")

    if not data:
        return {
            "success": True,
            "found": False,
            "message": "Aucun objet OSM trouvé.",
            "osm_type": osm_type,
            "osm_id": osm_id
        }

    item = data[0]

    return {
        "success": True,
        "found": True,
        "name": item.get("name") or item.get("display_name"),
        "address": item.get("display_name"),
        "latitude": float(item["lat"]),
        "longitude": float(item["lon"]),
        "osm_type": item.get("osm_type"),
        "osm_id": item.get("osm_id"),
        "category": item.get("category"),
        "type": item.get("type"),
        "provider": "OpenStreetMap / Nominatim"
    }

async def search_nearby_places(
    latitude: float,
    longitude: float,
    category: str,
    radius: int = 3000,
    limit: int = 30 ) -> dict:
    
        if (
            isinstance(latitude, bool)
            or not isinstance(latitude, (int, float))
            or not -90 <= latitude <= 90
        ):
            raise ValueError("Latitude invalide.")

        if (
            isinstance(longitude, bool)
            or not isinstance(longitude, (int, float))
            or not -180 <= longitude <= 180
        ):
            raise ValueError("Longitude invalide.")

        if not isinstance(category, str):
            raise ValueError("La catégorie doit être une chaîne.")

        category = category.strip().lower()

        if category not in NEARBY_CATEGORIES:
            raise ValueError(
                f"Catégorie invalide. Catégories autorisées : "
                f"{', '.join(NEARBY_CATEGORIES)}"
            )

        if isinstance(radius, bool) or not isinstance(radius, int):
            raise ValueError("Le rayon doit être un entier.")

        if not 100 <= radius <= 5000:
            raise ValueError("Le rayon doit être compris entre 100 et 5000 mètres.")

        if isinstance(limit, bool) or not isinstance(limit, int):
            raise ValueError("La limite doit être un entier.")

        if not 1 <= limit <= 50:
            raise ValueError("La limite doit être comprise entre 1 et 50.")

        osm_key, osm_value = NEARBY_CATEGORIES[category]

        overpass_query = f"""
        [out:json][timeout:25];
        (
        node(around:{radius},{latitude},{longitude})["{osm_key}"="{osm_value}"];
        way(around:{radius},{latitude},{longitude})["{osm_key}"="{osm_value}"];
        relation(around:{radius},{latitude},{longitude})["{osm_key}"="{osm_value}"];
        );
        out center;
        """

        headers = {
            "User-Agent": USER_AGENT
        }

        try:
            async with httpx.AsyncClient(
                timeout=35.0,
                headers=headers
            ) as client:
                response = await client.post(
                    OVERPASS_URL,
                    data={"data": overpass_query}
                )
                response.raise_for_status()
                data = response.json()

        except httpx.HTTPStatusError as error:
            raise OSMServiceError(
                f"Overpass a retourné une erreur HTTP : "
                f"{error.response.status_code}"
            ) from error

        except httpx.RequestError as error:
            raise OSMServiceError(
                "Impossible de communiquer avec Overpass API."
            ) from error

        except ValueError as error:
            raise OSMServiceError(
                "La réponse Overpass n'est pas un JSON valide."
            ) from error

        if not isinstance(data, dict) or not isinstance(
            data.get("elements"), list
        ):
            raise OSMServiceError("Réponse Overpass invalide.")

        places = []

        for item in data["elements"]:
            tags = item.get("tags") or {}
            center = item.get("center") or {}

            lat = item.get("lat", center.get("lat"))
            lon = item.get("lon", center.get("lon"))

            if lat is None or lon is None:
                continue

            try:
                lat = float(lat)
                lon = float(lon)
            except (TypeError, ValueError):
                continue

            
            places.append({
                "name": tags.get("name") or tags.get("name:fr"),

                # GPS coordinates
                "latitude": lat,
                "longitude": lon,

                # Full address when available in OSM
                "address": build_address(tags),

                # OpenStreetMap map link
                "map_url": (
                    f"https://www.openstreetmap.org/"
                    f"?mlat={lat}&mlon={lon}#map=18/{lat}/{lon}"
                ),

                # Distance from the searched position
                "distance_km": calculate_distance_km(
                    latitude,
                    longitude,
                    lat,
                    lon
                ),

                "osm_type": item.get("type"),
                "osm_id": item.get("id"),
                "category": category,
                "phone": tags.get("phone"),
                "opening_hours": tags.get("opening_hours")
            })

        places.sort(key=lambda place: place["distance_km"])


        return {
            "success": True,
            "category": category,
            "latitude": latitude,
            "longitude": longitude,
            "radius": radius,
            "count": len(places[:limit]),
            "places": places[:limit],
            "provider": "OpenStreetMap / Overpass API"
        }

def calculate_distance_km(lat1, lon1, lat2, lon2):
    """Calculate the straight-line distance between two GPS points."""

    earth_radius = 6371.0

    lat1, lon1, lat2, lon2 = map(
        math.radians,
        [lat1, lon1, lat2, lon2]
    )

    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return round(earth_radius * c, 2)


def build_address(tags):
    """Build an address from available OpenStreetMap tags."""

    if tags.get("addr:full"):
        return tags["addr:full"]

    parts = [
        tags.get("addr:housenumber"),
        tags.get("addr:street"),
        tags.get("addr:postcode"),
        tags.get("addr:city"),
        tags.get("addr:country")
    ]

    address = ", ".join(part for part in parts if part)

    return address if address else None


