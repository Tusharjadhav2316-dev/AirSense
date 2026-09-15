import datetime
import pandas as pd
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models.aqi import AQIReading
from app.core.aqi_categories import get_aqi_category

# Named constant for anomaly detection threshold (25% above rolling average)
ANOMALY_THRESHOLD_RATIO = 1.25

def compute_rolling_and_anomalies(df: pd.DataFrame, window: int = 7) -> pd.DataFrame:
    """
    Pure pandas data processing function:
    1. Sorts readings chronologically
    2. Calculates rolling N-day average AQI
    3. Flags statistical anomalies where AQI > 25% above rolling average
    """
    if df.empty:
        return df

    # Ensure chronological order
    df = df.sort_values(by="fetched_at", ascending=True).copy()
    
    # Calculate rolling average (min_periods=1 to support initial days)
    df["rolling_avg"] = df["aqi_value"].rolling(window=window, min_periods=1).mean().round(1)
    
    # Flag anomaly if actual AQI exceeds rolling average by > 25%
    df["is_anomaly"] = df["aqi_value"] > (df["rolling_avg"] * ANOMALY_THRESHOLD_RATIO)
    
    return df

def get_empty_trend_response(city_name: str, days: int) -> Dict[str, Any]:
    """Returns an honest empty historical trend structure for locations without recorded history."""
    return {
        "city": city_name,
        "days": days,
        "trend": [],
        "calendar_heatmap": [],
        "summary": {
            "average_aqi": 0.0,
            "highest_aqi": 0,
            "highest_aqi_date": None,
            "lowest_aqi": None,
            "lowest_aqi_date": None,
            "anomaly_count": 0,
            "average_aqi_30d": 0.0,
            "anomaly_count_30d": 0,
            "days_in_good_range_30d": 0,
            "total_observations": 0
        },
        "insight": {
            "headline": f"Insufficient historical telemetry logged for {city_name} yet.",
            "direction": "insufficient_data",
            "percentage_change": 0.0,
            "absolute_change": 0.0,
            "dominant_driver": "PM2.5",
            "health_meaning": "AirSense requires persistent historical observations to establish a statistically reliable trend.",
            "recommended_action": "Refer to the live Dashboard for current atmospheric health guidance."
        },
        "data_available": False
    }

def get_aqi_trend_analysis(
    db: Session,
    city_name: str,
    days: int = 7,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    health_profile: str = "none"
) -> Dict[str, Any]:
    """
    Pulls historical AQI log entries for a city or coordinates from SQLite, converts to pandas DataFrame,
    runs statistical rolling averages, anomaly detection, calendar heatmap, and insights summary.
    If no history is recorded, returns clean empty structure without fabricating synthetic curves.
    """
    clean_city = (city_name or "").strip()
    cutoff = datetime.datetime.utcnow() - datetime.timedelta(days=days)
    
    # Query database by coordinates (approximate box) or city name
    query = db.query(AQIReading)
    if lat is not None and lon is not None:
        query = query.filter(
            AQIReading.lat.between(lat - 0.15, lat + 0.15),
            AQIReading.lon.between(lon - 0.15, lon + 0.15)
        )
    elif clean_city:
        query = query.filter(AQIReading.city_name.ilike(f"%{clean_city}%"))
    else:
        return get_empty_trend_response(clean_city or "Unknown", days)

    readings = query.filter(AQIReading.fetched_at >= cutoff).order_by(AQIReading.fetched_at.asc()).all()
    
    if not readings:
        # Check without strict date cutoff if recent records are sparse
        readings = query.order_by(AQIReading.fetched_at.asc()).limit(300).all()

    if not readings:
        return get_empty_trend_response(clean_city or "Selected Location", days)

    # Convert SQLAlchemy objects to pandas DataFrame
    data_dicts = [
        {
            "id": r.id,
            "city_name": r.city_name,
            "fetched_at": r.fetched_at,
            "date_day": r.fetched_at.strftime("%Y-%m-%d") if r.fetched_at else "2026-08-01",
            "date_str": r.fetched_at.strftime("%Y-%m-%d %H:%M") if r.fetched_at else str(r.timestamp),
            "aqi_value": r.aqi_value,
            "category": r.category or get_aqi_category(r.aqi_value)["category"],
            "dominant_pollutant": r.dominant_pollutant or "PM2.5",
            "pm25": r.pm25,
            "pm10": r.pm10
        }
        for r in readings
    ]
    
    df = pd.DataFrame(data_dicts)
    
    # Compute pandas rolling averages & anomaly flags
    df = compute_rolling_and_anomalies(df, window=min(days, 7))
    
    # Summary Statistics via Pandas aggregations
    avg_aqi = round(float(df["aqi_value"].mean()), 1)
    max_idx = df["aqi_value"].idxmax()
    max_row = df.loc[max_idx]
    highest_aqi = int(max_row["aqi_value"])
    highest_aqi_date = str(max_row["date_day"])

    min_idx = df["aqi_value"].idxmin()
    min_row = df.loc[min_idx]
    lowest_aqi = int(min_row["aqi_value"])
    lowest_aqi_date = str(min_row["date_day"])

    anomaly_count = int(df["is_anomaly"].sum())
    good_days_count = int((df["aqi_value"] <= 50).sum())
    total_obs = len(df)

    # Mathematical Change Calculations (Start vs End)
    if total_obs >= 2:
        first_aqi = float(df.iloc[0]["aqi_value"])
        latest_aqi = float(df.iloc[-1]["aqi_value"])
        abs_change = round(latest_aqi - first_aqi, 1)
        if first_aqi > 0:
            pct_change = round(((latest_aqi - first_aqi) / first_aqi) * 100, 1)
        else:
            pct_change = 0.0
    else:
        abs_change = 0.0
        pct_change = 0.0

    # Trend Direction Determination
    if abs_change <= -5 or pct_change <= -5.0:
        direction = "improving"
    elif abs_change >= 5 or pct_change >= 5.0:
        direction = "worsening"
    else:
        direction = "stable"

    # Dominant Pollutant Driver from actual observations
    dominant_series = df["dominant_pollutant"].dropna()
    if not dominant_series.empty:
        dominant_driver = str(dominant_series.mode().iloc[0])
    else:
        dominant_driver = "PM2.5"

    # Synthesize Non-Diagnostic Health Meaning & Recommended Action
    loc_display = readings[0].city_name if readings else clean_city
    from app.services.personalization import normalize_health_profile
    profile_lower = normalize_health_profile(health_profile)

    if direction == "worsening":
        headline = f"Air pollution in {loc_display} has increased (+{abs_change} AQI pts / {pct_change:+.1f}%) over recent observations."
        if profile_lower == "asthma":
            health_meaning = f"Rising {dominant_driver} levels may aggravate airway responsiveness and increase respiratory symptoms."
            recommended_action = "Consider keeping reliever medications accessible and limiting vigorous outdoor exercise."
        elif profile_lower in ("child", "elderly"):
            health_meaning = f"Elevated particulate trends indicate less favorable conditions for sensitive age groups."
            recommended_action = "Consider shorter outdoor sessions and moving intensive activities indoors."
        elif profile_lower == "outdoor_worker":
            health_meaning = f"Increasing {dominant_driver} concentration compounds cumulative daily occupational exposure."
            recommended_action = "Consider scheduling frequent indoor rest breaks away from traffic corridors."
        else:
            health_meaning = f"Air quality is becoming less favorable for prolonged continuous outdoor exertion."
            recommended_action = "Consider monitoring live readings before planning extended outdoor exercise."
    elif direction == "improving":
        headline = f"Air quality in {loc_display} has improved ({abs_change} AQI pts / {pct_change:+.1f}%) across observed records."
        if profile_lower == "asthma":
            health_meaning = f"Decreasing {dominant_driver} levels provide improved respiratory comfort and lower bronchial irritation risk."
            recommended_action = "Atmospheric conditions are more favorable for outdoor recreation."
        elif profile_lower == "outdoor_worker":
            health_meaning = f"Lower ambient particulate burden reduces cumulative daily inhalation dose for outdoor shifts."
            recommended_action = "Conditions support standard outdoor work routines."
        elif profile_lower in ("child", "elderly"):
            health_meaning = f"Reduced particulate exposure creates safer conditions for outdoor walks and active play."
            recommended_action = "Favorable window for routine outdoor exercise and recreation."
        else:
            health_meaning = f"Decreasing {dominant_driver} concentrations reduce exposure risk for general and sensitive populations."
            recommended_action = "Current atmospheric conditions are favorable for routine outdoor activities."
    else:
        headline = f"Air quality in {loc_display} has remained relatively stable (average AQI {avg_aqi})."
        if profile_lower == "asthma":
            health_meaning = f"Atmospheric {dominant_driver} levels have remained steady. Continue monitoring symptoms if sensitive."
            recommended_action = "Maintain your standard respiratory management plan."
        elif profile_lower == "outdoor_worker":
            health_meaning = f"Consistent {dominant_driver} levels indicate steady baseline occupational exposure."
            recommended_action = "Follow regular hydration and rest protocols during extended outdoor shifts."
        else:
            health_meaning = f"Atmospheric {dominant_driver} levels have shown consistent baseline concentrations."
            recommended_action = "Continue following standard health guidance based on current category thresholds."

    # Build 30-day calendar heatmap dataset grouped by day
    heatmap_df = df.groupby("date_day").agg({
        "aqi_value": "mean",
        "category": "last"
    }).reset_index()

    calendar_heatmap = []
    for _, hrow in heatmap_df.iterrows():
        calendar_heatmap.append({
            "date": str(hrow["date_day"]),
            "aqi": int(round(hrow["aqi_value"])),
            "severity_category": str(hrow["category"])
        })

    # Build trend points array
    trend_points: List[Dict[str, Any]] = []
    for _, row in df.iterrows():
        trend_points.append({
            "date": str(row["date_str"]),
            "aqi": int(row["aqi_value"]),
            "rolling_avg": float(row["rolling_avg"]),
            "is_anomaly": bool(row["is_anomaly"]),
            "pm25": float(row["pm25"]) if pd.notna(row.get("pm25")) else None,
            "pm10": float(row["pm10"]) if pd.notna(row.get("pm10")) else None,
            "dominant_pollutant": str(row["dominant_pollutant"]) if pd.notna(row.get("dominant_pollutant")) else None
        })

    return {
        "city": readings[0].city_name if readings else clean_city,
        "days": days,
        "trend": trend_points,
        "calendar_heatmap": calendar_heatmap,
        "summary": {
            "average_aqi": avg_aqi,
            "highest_aqi": highest_aqi,
            "highest_aqi_date": highest_aqi_date,
            "lowest_aqi": lowest_aqi,
            "lowest_aqi_date": lowest_aqi_date,
            "anomaly_count": anomaly_count,
            "average_aqi_30d": avg_aqi,
            "anomaly_count_30d": anomaly_count,
            "days_in_good_range_30d": good_days_count,
            "total_observations": total_obs
        },
        "insight": {
            "headline": headline,
            "direction": direction,
            "percentage_change": pct_change,
            "absolute_change": abs_change,
            "dominant_driver": dominant_driver,
            "health_meaning": health_meaning,
            "recommended_action": recommended_action
        },
        "data_available": True
    }
