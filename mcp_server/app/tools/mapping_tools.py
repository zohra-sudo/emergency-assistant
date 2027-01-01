
from fastmcp import FastMCP

from app.services.osm_service import (
    search_place as search_place_service,
    reverse_geocode as reverse_geocode_service,
    lookup_place as lookup_place_service,
    search_nearby_places as search_nearby_places_service,
    OSMServiceError
)


def register_mapping_tools(mcp: FastMCP):
    """
    Register geographic mapping tools
    in the MCP server.
    """

    @mcp.tool()
    async def search_place(
        query: str,
        limit: int = 5
    ) -> dict:
        """
        Search for a geographic place using OpenStreetMap.

        Args:
            query: Name or address of the place.
            limit: Maximum number of results (1 to 10).

        Returns:
            Structured geographic information:
            name, address, latitude, longitude and OSM ID.
        """

        try:
            result = await search_place_service(
                query=query,
                limit=limit
            )

            return result

        except ValueError as error:
            return {
                "success": False,
                "error": {
                    "code": "INVALID_INPUT",
                    "message": str(error)
                }
            }

        except OSMServiceError as error:
            return {
                "success": False,
                "error": {
                    "code": "OSM_SERVICE_ERROR",
                    "message": str(error)
                }
            }

    
    @mcp.tool()
    async def reverse_geocode(latitude: float, longitude: float) -> dict:
        """
        Get an address from GPS coordinates using OpenStreetMap.
        """
        try:
            return await reverse_geocode_service(
                latitude=latitude,
                longitude=longitude
            )

        except ValueError as error:
            return {
                "success": False,
                "error": {
                    "code": "INVALID_INPUT",
                    "message": str(error)
                }
            }

        except OSMServiceError as error:
            return {
                "success": False,
                "error": {
                    "code": "OSM_SERVICE_ERROR",
                    "message": str(error)
                }
            }
    
    @mcp.tool()
    async def get_place_details(osm_type: str, osm_id: int) -> dict:
        """Get details of an OpenStreetMap object."""

        try:
            return await lookup_place_service(
                osm_type=osm_type,
                osm_id=osm_id
            )

        except ValueError as error:
            return {
                "success": False,
                "error": {
                    "code": "INVALID_INPUT",
                    "message": str(error)
                }
            }

        except OSMServiceError as error:
            return {
                "success": False,
                "error": {
                    "code": "OSM_SERVICE_ERROR",
                    "message": str(error)
                }
            }
    
    @mcp.tool()
    async def search_nearby_places(
        latitude: float,
        longitude: float,
        category: str,
        radius: int = 3000,
        limit: int = 30
    ) -> dict:
        """
        Search nearby hospitals, clinics, pharmacies and
        other emergency-related services.
        """

        try:
            return await search_nearby_places_service(
                latitude=latitude,
                longitude=longitude,
                category=category,
                radius=radius,
                limit=limit
            )

        except ValueError as error:
            return {
                "success": False,
                "error": {
                    "code": "INVALID_INPUT",
                    "message": str(error)
                }
            }

        except OSMServiceError as error:
            return {
                "success": False,
                "error": {
                    "code": "OSM_SERVICE_ERROR",
                    "message": str(error)
                }
            }


