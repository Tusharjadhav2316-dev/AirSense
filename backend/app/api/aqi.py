from fastapi import APIRouter, Query, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional, List, Dict, Any
from app.core.database import get_db
from app.core.aqi_categories import get_aqi_category
from app.schemas.aqi import AQICurrentResponse, AQIForecastResponse
from app.schemas.analytics import AQITrendResponse
from app.services.openmeteo import fetch_current_aqi, fetch_forecast_aqi, search_locations, validate_coordinates
from app.services.db_service import get_cached_aqi_reading, log_aqi_reading
from app.services.analytics import get_aqi_trend_analysis

router = APIRouter(prefix="/aqi", tags=["Air Quality Data & Analytics"])

@router.get("/locations", response_model=List[Dict[str, Any]], summary="Search Global Locations via Geocoding")
async def get_locations(
    q: str = Query(..., min_length=2, description="City or region name to search for", examples=["London"])
):
    """
    Dynamically searches Open-Meteo geocoding database for cities, towns, and regions globally.
    Returns array of matching locations with canonical names, admin regions, countries, and coordinates.
    """
    return await search_locations(query=q, count=8)

@router.get("/current", response_model=AQICurrentResponse, summary="Get Live AQI & Pollutants (Cached 10m)")
async def get_current_aqi(
    city: Optional[str] = Query(None, description="Name of the city to search for (e.g. Pune, Delhi, London)"),
    lat: Optional[float] = Query(None, description="Target location latitude (-90 to 90)"),
    lon: Optional[float] = Query(None, description="Target location longitude (-180 to 180)"),
    db: Session = Depends(get_db)
):
    """
    Returns current US AQI, pollutant breakdown, and category metadata for a city or coordinates.
    - If fetched within the last 10 minutes, serves instantly from local SQLite cache.
    - Otherwise, queries Open-Meteo live API and persists the reading to the database.
    """
    if lat is not None and lon is not None:
        valid_lat, valid_lon = validate_coordinates(lat, lon)
    elif not city or not city.strip():
        # Default fallback city only if completely empty parameters provided
        city = "Pune"

    # Check cache if querying by city name without explicit coordinates
    if city and (lat is None or lon is None):
        cached_row = get_cached_aqi_reading(db, city_name=city, cache_minutes=10)
        if cached_row:
            cat_info = get_aqi_category(cached_row.aqi_value)
            return AQICurrentResponse(
                city=cached_row.city_name,
                country="",
                latitude=cached_row.lat,
                longitude=cached_row.lon,
                aqi=cached_row.aqi_value,
                category=cached_row.category,
                category_color=cat_info["color"],
                category_description=cat_info["description"],
                dominant_pollutant=cached_row.dominant_pollutant,
                pollutants={
                    "pm2_5": cached_row.pm25,
                    "pm10": cached_row.pm10,
                    "o3": cached_row.o3,
                    "no2": cached_row.no2,
                    "so2": cached_row.so2,
                    "co": cached_row.co
                },
                timestamp=cached_row.timestamp,
                data_source="SQLite Cache (Open-Meteo)"
            )
    
    live_data = await fetch_current_aqi(city_name=city, lat=lat, lon=lon)
    log_aqi_reading(db, live_data)
    return live_data

@router.get("/forecast", response_model=AQIForecastResponse, summary="Get 24-48h AQI Forecast for a Location")
async def get_forecast_aqi(
    city: Optional[str] = Query(None, description="Name of the city (e.g. Pune, Delhi, London)"),
    lat: Optional[float] = Query(None, description="Target location latitude (-90 to 90)"),
    lon: Optional[float] = Query(None, description="Target location longitude (-180 to 180)")
):
    """
    Fetches 24-48 hour hourly forecast data of US AQI and key pollutants from Open-Meteo.
    """
    if (lat is None or lon is None) and (not city or not city.strip()):
        city = "Pune"
    return await fetch_forecast_aqi(city_name=city, lat=lat, lon=lon)

@router.get("/trend", response_model=AQITrendResponse, summary="Get Historical Trend & Anomaly Analytics (pandas)")
async def get_trend_analytics(
    city: Optional[str] = Query(None, description="Name of the city to analyze"),
    lat: Optional[float] = Query(None, description="Location latitude"),
    lon: Optional[float] = Query(None, description="Location longitude"),
    days: int = Query(7, ge=1, le=90, description="Number of days range for rolling analytics (default 7 days)"),
    health_profile: str = Query("none", description="User health profile for contextual guidance"),
    db: Session = Depends(get_db)
):
    """
    Data Analytics Endpoint (pandas-powered):
    1. Loads historical DB logs for requested location into a pandas DataFrame.
    2. Calculates rolling average AQI, statistical anomalies (>25% spike), and trajectory.
    3. Synthesizes evidence-grounded non-diagnostic health interpretation.
    """
    if lat is not None and lon is not None:
        valid_lat, valid_lon = validate_coordinates(lat, lon)
        target_city = city.strip() if city and city.strip() else "Selected Location"
        return get_aqi_trend_analysis(db, city_name=target_city, days=days, lat=valid_lat, lon=valid_lon, health_profile=health_profile)

    target_city = city.strip() if city and city.strip() else "Pune"
    return get_aqi_trend_analysis(db, city_name=target_city, days=days, lat=None, lon=None, health_profile=health_profile)
