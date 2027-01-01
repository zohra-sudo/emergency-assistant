
from pydantic import BaseModel, Field
from typing import Optional


class Place(BaseModel):
    """
    Represents a geographic place returned by OpenStreetMap.
    """

    name: Optional[str] = None
    address: Optional[str] = None

    latitude: float = Field(
        ge=-90,
        le=90
    )

    longitude: float = Field(
        ge=-180,
        le=180
    )

    osm_type: Optional[str] = None
    osm_id: Optional[int] = None

    category: Optional[str] = None
    type: Optional[str] = None


class PlaceSearchResponse(BaseModel):
    """
    Structured response for a geographic place search.
    """

    success: bool

    query: str

    count: int = Field(ge=0)

    places: list[Place]

    provider: str
