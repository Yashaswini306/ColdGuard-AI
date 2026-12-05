"""
Real Road-Network Routing Engine via OSRM (Open Source Routing Machine).

Queries:
    https://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}?overview=full&geometries=geojson

Provides an automatic Haversine * 1.35 road-tortuosity fallback with interpolated
NH-275 highway waypoints when offline or if the public OSRM server is unreachable.
"""

import math
from functools import lru_cache
from typing import Any, Dict, List, Tuple
import httpx

OSRM_BASE_URL = "https://router.project-osrm.org/route/v1/driving"
AVERAGE_REEFER_SPEED_KMH = 48.0
ROAD_TORTUOSITY_FACTOR = 1.35

# Canonical NH-275 (Bengaluru - Bidadi - Ramanagara - Channapatna - Maddur - Mandya - Srirangapatna - Mysuru)
NH275_CORRIDOR_WAYPOINTS: List[Tuple[float, float]] = [
    (12.9716, 77.5946),  # Bengaluru
    (12.8980, 77.4820),  # Kengeri
    (12.8016, 77.3828),  # Bidadi
    (12.7209, 77.2799),  # Ramanagara
    (12.6518, 77.2089),  # Channapatna
    (12.5844, 77.0450),  # Maddur
    (12.5218, 76.8951),  # Mandya
    (12.4181, 76.6947),  # Srirangapatna
    (12.2958, 76.6394),  # Mysuru
]


def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2.0) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c


def _build_fallback_geometry(
    lat1: float, lon1: float, lat2: float, lon2: float
) -> List[List[float]]:
    """Build an intermediate highway-aligned coordinate polyline between two points."""
    points: List[List[float]] = [[round(lat1, 5), round(lon1, 5)]]
    min_lat, max_lat = min(lat1, lat2), max(lat1, lat2)
    min_lng, max_lng = min(lon1, lon2), max(lon1, lon2)

    between = [
        wp
        for wp in NH275_CORRIDOR_WAYPOINTS
        if (min_lat - 0.02 <= wp[0] <= max_lat + 0.02)
        and (min_lng - 0.02 <= wp[1] <= max_lng + 0.02)
    ]
    # Sort by distance from start point
    between.sort(key=lambda wp: haversine_distance_km(lat1, lon1, wp[0], wp[1]))
    for wp in between:
        if haversine_distance_km(lat1, lon1, wp[0], wp[1]) > 0.4 and haversine_distance_km(
            lat2, lon2, wp[0], wp[1]
        ) > 0.4:
            points.append([wp[0], wp[1]])

    points.append([round(lat2, 5), round(lon2, 5)])
    return points


@lru_cache(maxsize=256)
def _cached_osrm_route(
    lat1_r: float, lon1_r: float, lat2_r: float, lon2_r: float
) -> Dict[str, Any]:
    url = (
        f"{OSRM_BASE_URL}/{lon1_r},{lat1_r};{lon2_r},{lat2_r}"
        "?overview=full&geometries=geojson"
    )
    try:
        with httpx.Client(timeout=2.5) as client:
            resp = client.get(url)
            if resp.status_code == 200:
                payload = resp.json()
                routes = payload.get("routes") or []
                if routes:
                    route = routes[0]
                    distance_km = round(float(route["distance"]) / 1000.0, 2)
                    duration_mins = round(float(route["duration"]) / 60.0, 1)
                    raw_coords = route.get("geometry", {}).get("coordinates", [])
                    # Convert GeoJSON [lon, lat] -> Leaflet [lat, lon]
                    coords_lat_lng = [[round(c[1], 5), round(c[0], 5)] for c in raw_coords]
                    if coords_lat_lng:
                        return {
                            "distance_km": distance_km,
                            "duration_minutes": max(1.0, duration_mins),
                            "coordinates": coords_lat_lng,
                            "source": "OSRM_LIVE",
                        }
    except Exception:
        pass

    # Clean Haversine * 1.35 road-tortuosity fallback
    straight_km = haversine_distance_km(lat1_r, lon1_r, lat2_r, lon2_r)
    road_km = round(straight_km * ROAD_TORTUOSITY_FACTOR, 2)
    duration_mins = round((road_km / AVERAGE_REEFER_SPEED_KMH) * 60.0, 1)
    return {
        "distance_km": road_km,
        "duration_minutes": max(1.0, duration_mins),
        "coordinates": _build_fallback_geometry(lat1_r, lon1_r, lat2_r, lon2_r),
        "source": "TORTUOSITY_1.35_FALLBACK",
    }


def get_road_route(
    lat1: float, lon1: float, lat2: float, lon2: float
) -> Dict[str, Any]:
    """
    Returns real driving route metadata and Leaflet [lat, lng] polyline coordinates.
    """
    # Round to 4 decimals (~11m) to maximize LRU cache hits for moving trucks
    return _cached_osrm_route(
        round(float(lat1), 4),
        round(float(lon1), 4),
        round(float(lat2), 4),
        round(float(lon2), 4),
    )


def get_nh275_corridor_route() -> Dict[str, Any]:
    """
    Returns full OSRM driving geometry for the Bengaluru -> Mysuru (NH-275) corridor.
    """
    origin = NH275_CORRIDOR_WAYPOINTS[0]
    dest = NH275_CORRIDOR_WAYPOINTS[-1]
    return get_road_route(origin[0], origin[1], dest[0], dest[1])
