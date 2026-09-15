import asyncio
import httpx
from typing import Dict, Any, Tuple, List, Optional
from fastapi import HTTPException
from app.core.aqi_categories import get_aqi_category, determine_dominant_pollutant

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

def validate_coordinates(lat: float, lon: float) -> Tuple[float, float]:
    """Validates latitude (-90 to +90) and longitude (-180 to +180) ranges."""
    try:
        lat_f = float(lat)
        lon_f = float(lon)
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="Invalid coordinates: latitude and longitude must be numbers.")

    if not (-90.0 <= lat_f <= 90.0):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid latitude {lat_f}. Latitude must be between -90.0 and +90.0."
        )
    if not (-180.0 <= lon_f <= 180.0):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid longitude {lon_f}. Longitude must be between -180.0 and +180.0."
        )

    return lat_f, lon_f

async def search_locations(query: str, count: int = 5) -> List[Dict[str, Any]]:
    """
    Searches for global locations matching query string using Open-Meteo Geocoding API.
    Returns list of location objects with coordinates, region, and country metadata.
    """
    clean_q = (query or "").strip()
    if not clean_q or len(clean_q) < 2:
        return []

    for attempt in range(2):
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(
                    GEOCODING_URL,
                    params={"name": clean_q, "count": max(1, min(count, 20)), "language": "en", "format": "json"}
                )
                response.raise_for_status()
                data = response.json()
                results = data.get("results") or []

                locations = []
                for item in results:
                    name = item.get("name", "")
                    admin1 = item.get("admin1", "")
                    country = item.get("country", "")
                    country_code = item.get("country_code", "")
                    lat = item.get("latitude")
                    lon = item.get("longitude")
                    timezone = item.get("timezone", "auto")

                    if lat is None or lon is None:
                        continue

                    display_parts = [name]
                    if admin1 and admin1 != name:
                        display_parts.append(admin1)
                    if country:
                        display_parts.append(country)

                    locations.append({
                        "name": name,
                        "admin1": admin1,
                        "country": country,
                        "country_code": country_code,
                        "latitude": float(lat),
                        "longitude": float(lon),
                        "timezone": timezone,
                        "display_name": ", ".join(display_parts)
                    })

                return locations
        except Exception as e:
            if attempt == 0:
                await asyncio.sleep(0.5)
                continue
            print(f"[WARN] Open-Meteo geocoding search failed ({clean_q}): {e}")
            return []
    return []

async def geocode_city(city_name: str) -> Tuple[float, float, str, str]:
    """
    Converts a city name search into (latitude, longitude, formatted_city_name, country).
    Raises HTTPException 404 if city is not found. Includes retry logic for API resilience.
    """
    clean_city = (city_name or "").strip()
    if not clean_city:
        raise HTTPException(status_code=400, detail="City name parameter cannot be empty.")
    
    last_err = None
    for attempt in range(3):
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                response = await client.get(
                    GEOCODING_URL,
                    params={"name": clean_city, "count": 1, "language": "en", "format": "json"}
                )
                response.raise_for_status()
                data = response.json()
                results = data.get("results")
                if not results or len(results) == 0:
                    raise HTTPException(status_code=404, detail=f"Location '{clean_city}' not found.")
                
                loc = results[0]
                lat = loc.get("latitude")
                lon = loc.get("longitude")
                name = loc.get("name", clean_city)
                country = loc.get("country", "")
                admin1 = loc.get("admin1", "")

                display_name = f"{name}, {admin1}" if admin1 and admin1 != name else name
                return float(lat), float(lon), display_name, country
        except HTTPException:
            raise
        except Exception as e:
            last_err = e
            await asyncio.sleep(0.5)

    raise HTTPException(status_code=503, detail=f"Geocoding service unavailable: {str(last_err)}")

async def fetch_current_aqi(
    city_name: Optional[str] = None,
    lat: Optional[float] = None,
    lon: Optional[float] = None
) -> Dict[str, Any]:
    """
    Fetches real-time AQI and pollutant breakdown for given coordinates or city from Open-Meteo.
    Coordinate-first: If lat and lon are provided, queries Open-Meteo directly.
    """
    if lat is not None and lon is not None:
        target_lat, target_lon = validate_coordinates(lat, lon)
        display_name = (city_name or "").strip() or f"{target_lat:.3f}, {target_lon:.3f}"
        country = ""
    elif city_name and city_name.strip():
        target_lat, target_lon, display_name, country = await geocode_city(city_name)
    else:
        raise HTTPException(status_code=400, detail="Either location coordinates (lat, lon) or city name must be provided.")
    
    params = {
        "latitude": target_lat,
        "longitude": target_lon,
        "current": ["us_aqi", "pm2_5", "pm10", "ozone", "nitrogen_dioxide", "sulphur_dioxide", "carbon_monoxide"],
        "timezone": "auto"
    }

    last_err = None
    for attempt in range(3):
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                response = await client.get(AIR_QUALITY_URL, params=params)
                response.raise_for_status()
                data = response.json()
                current = data.get("current", {})
                if not current:
                    raise HTTPException(status_code=404, detail=f"Air quality data unavailable for '{display_name}'.")

                raw_aqi = current.get("us_aqi")
                aqi_val = int(raw_aqi) if raw_aqi is not None else 0

                pollutants = {
                    "pm2_5": current.get("pm2_5"),
                    "pm10": current.get("pm10"),
                    "o3": current.get("ozone"),
                    "no2": current.get("nitrogen_dioxide"),
                    "so2": current.get("sulphur_dioxide"),
                    "co": current.get("carbon_monoxide")
                }

                category_info = get_aqi_category(aqi_val)
                dominant = determine_dominant_pollutant(pollutants)

                return {
                    "city": display_name,
                    "country": country,
                    "latitude": target_lat,
                    "longitude": target_lon,
                    "aqi": aqi_val,
                    "category": category_info["category"],
                    "category_color": category_info["color"],
                    "category_description": category_info["description"],
                    "dominant_pollutant": dominant,
                    "pollutants": pollutants,
                    "timestamp": current.get("time", ""),
                    "data_source": "Open-Meteo Air Quality API"
                }
        except HTTPException:
            raise
        except Exception as e:
            last_err = e
            await asyncio.sleep(0.5)

    raise HTTPException(status_code=503, detail=f"Air Quality API unavailable: {str(last_err)}")

async def fetch_forecast_aqi(
    city_name: Optional[str] = None,
    lat: Optional[float] = None,
    lon: Optional[float] = None
) -> Dict[str, Any]:
    """
    Fetches 24-48 hour hourly forecast of AQI and key pollutants for coordinates or city name.
    """
    if lat is not None and lon is not None:
        target_lat, target_lon = validate_coordinates(lat, lon)
        display_name = (city_name or "").strip() or f"{target_lat:.3f}, {target_lon:.3f}"
        country = ""
    elif city_name and city_name.strip():
        target_lat, target_lon, display_name, country = await geocode_city(city_name)
    else:
        raise HTTPException(status_code=400, detail="Either location coordinates (lat, lon) or city name must be provided.")

    params = {
        "latitude": target_lat,
        "longitude": target_lon,
        "hourly": ["us_aqi", "pm2_5", "pm10", "ozone", "nitrogen_dioxide"],
        "forecast_days": 2,
        "timezone": "auto"
    }

    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            response = await client.get(AIR_QUALITY_URL, params=params)
            response.raise_for_status()
            data = response.json()
    except httpx.HTTPError as e:
        raise HTTPException(status_code=503, detail=f"Air Quality forecast request failed: {str(e)}")

    hourly = data.get("hourly", {})
    times = hourly.get("time", [])
    aqis = hourly.get("us_aqi", [])
    pm2_5_list = hourly.get("pm2_5", [])
    pm10_list = hourly.get("pm10", [])
    ozone_list = hourly.get("ozone", [])
    no2_list = hourly.get("nitrogen_dioxide", [])

    forecast_points = []
    for i in range(min(len(times), 48)):
        raw_aqi = aqis[i] if i < len(aqis) else None
        aqi_val = int(raw_aqi) if raw_aqi is not None else 0
        cat_info = get_aqi_category(aqi_val)

        forecast_points.append({
            "timestamp": times[i],
            "aqi": aqi_val,
            "category": cat_info["category"],
            "category_color": cat_info["color"],
            "pm2_5": pm2_5_list[i] if i < len(pm2_5_list) else None,
            "pm10": pm10_list[i] if i < len(pm10_list) else None,
            "o3": ozone_list[i] if i < len(ozone_list) else None,
            "no2": no2_list[i] if i < len(no2_list) else None
        })

    return {
        "city": display_name,
        "country": country,
        "latitude": target_lat,
        "longitude": target_lon,
        "forecast": forecast_points,
        "data_source": "Open-Meteo Air Quality API"
    }

async def fetch_historical_aqi(
    lat: float,
    lon: float,
    days: int = 30,
    city_name: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Fetches real past hourly AQI observations from Open-Meteo Air Quality API for any global coordinates.
    """
    target_lat, target_lon = validate_coordinates(lat, lon)
    clamped_days = max(1, min(days, 90))

    params = {
        "latitude": target_lat,
        "longitude": target_lon,
        "hourly": ["us_aqi", "pm2_5"],
        "past_days": clamped_days,
        "forecast_days": 1,
        "timezone": "auto"
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(AIR_QUALITY_URL, params=params)
            response.raise_for_status()
            data = response.json()
            hourly = data.get("hourly", {})
            times = hourly.get("time", [])
            aqis = hourly.get("us_aqi", [])

            points = []
            for i in range(min(len(times), len(aqis))):
                val = aqis[i]
                if val is not None:
                    points.append({
                        "timestamp": times[i],
                        "aqi": int(val)
                    })
            return points
    except Exception as e:
        print(f"[WARN] Open-Meteo historical API request failed: {e}")
        return []
