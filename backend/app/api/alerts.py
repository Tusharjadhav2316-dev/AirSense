import datetime
from typing import List, Optional, Set
from fastapi import APIRouter, HTTPException, Query, status
from app.schemas.alert import AlertItem, AlertListResponse, AlertEvaluationStatus
from app.services.openmeteo import fetch_current_aqi, validate_coordinates
from app.services.personalization import normalize_health_profile

router = APIRouter(prefix="/alerts", tags=["Alerts"])

# Set of dismissed alert IDs
DISMISSED_ALERT_IDS: Set[str] = set()

def reset_dismissed_alerts():
    """Clear all dismissed alerts (useful for test isolation)."""
    DISMISSED_ALERT_IDS.clear()

@router.get(
    "",
    response_model=AlertListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Active Air Quality Threshold Alerts & Live Status",
    description="Evaluates real-time environmental AQI for the monitored location against user thresholds."
)
async def get_alerts(
    city: Optional[str] = Query(None, description="Monitored city name"),
    lat: Optional[float] = Query(None, description="Monitored latitude"),
    lon: Optional[float] = Query(None, description="Monitored longitude"),
    threshold: Optional[int] = Query(None, ge=1, le=500, description="AQI threshold triggering alert"),
    threshold_aqi: Optional[int] = Query(None, ge=1, le=500, description="Alternative alias for threshold"),
    health_profile: str = Query("none", description="User health profile for targeted alert context")
) -> AlertListResponse:
    """
    Dynamically evaluates actual live environmental conditions for the monitored location.
    If actual AQI exceeds the threshold, an active alert is generated with verified pollutant data.
    """
    effective_threshold = threshold if threshold is not None else (threshold_aqi if threshold_aqi is not None else 100)
    target_city = city.strip() if city and city.strip() else None
    valid_lat = None
    valid_lon = None

    if lat is not None and lon is not None:
        valid_lat, valid_lon = validate_coordinates(lat, lon)
    elif not target_city:
        target_city = "Pune"

    try:
        current_data = await fetch_current_aqi(city_name=target_city, lat=valid_lat, lon=valid_lon)
        aqi_val = current_data.get("aqi", 0)
        loc_name = current_data.get("city", target_city or "Monitored Location")
        category = current_data.get("category", "Moderate")
        dominant = current_data.get("dominant_pollutant", "PM2.5")
        timestamp = current_data.get("timestamp") or datetime.datetime.utcnow().isoformat()
        difference = aqi_val - effective_threshold
        prof = normalize_health_profile(health_profile)

        # Determine Alert Evaluation State
        if aqi_val >= effective_threshold:
            alert_state = "exceeded"
            if prof == "asthma":
                health_ctx = f"Elevated {dominant} levels (AQI {aqi_val}) may increase airway sensitivity and trigger asthma symptoms."
                action_text = "Consider keeping fast-acting inhalers ready and reducing prolonged outdoor exertion."
            elif prof in ("child", "elderly"):
                health_ctx = f"Air pollution in {loc_name} has exceeded your safety threshold, presenting heightened exposure concern for sensitive age groups."
                action_text = "Consider moving outdoor activities indoors or scheduling workouts during lower-pollution windows."
            elif prof == "outdoor_worker":
                health_ctx = f"Prolonged continuous occupational exposure to current {dominant} levels (AQI {aqi_val}) compounds inhalation dose."
                action_text = "Consider scheduling intermittent indoor rest breaks away from heavy vehicle traffic."
            else:
                health_ctx = f"Air quality has exceeded your configured warning threshold of AQI {effective_threshold}."
                action_text = "Consider reducing prolonged or heavy outdoor exertion while levels remain elevated."
        elif aqi_val >= int(effective_threshold * 0.85):
            alert_state = "approaching"
            if prof == "asthma":
                health_ctx = f"Air quality in {loc_name} (AQI {aqi_val}) is approaching your threshold of {effective_threshold}. People sensitive to air pollution may want to be cautious with prolonged outdoor exposure."
            elif prof in ("child", "elderly"):
                health_ctx = f"Air quality in {loc_name} (AQI {aqi_val}) is approaching your alert threshold of {effective_threshold}. Consider planning outdoor activities for cleaner time windows."
            elif prof == "outdoor_worker":
                health_ctx = f"Air quality in {loc_name} (AQI {aqi_val}) is nearing your warning threshold of {effective_threshold}. Stay aware of outdoor shift conditions."
            else:
                health_ctx = f"Current air quality in {loc_name} is approaching your alert threshold (AQI {aqi_val} vs {effective_threshold})."
            action_text = "Monitor conditions if planning extended outdoor recreation later today."
        else:
            alert_state = "healthy"
            if prof == "asthma":
                health_ctx = f"Air quality in {loc_name} is comfortably within your safety threshold (AQI {aqi_val} vs {effective_threshold}). Low respiratory irritation risk."
            elif prof == "outdoor_worker":
                health_ctx = f"Air quality in {loc_name} is within your safety threshold (AQI {aqi_val} vs {effective_threshold}), favorable for full outdoor shifts."
            else:
                health_ctx = f"Air quality in {loc_name} is comfortably within your safety threshold (AQI {aqi_val} vs {effective_threshold})."
            action_text = "Atmospheric conditions are favorable for routine outdoor activities."

        evaluation = AlertEvaluationStatus(
            city=loc_name,
            lat=current_data.get("latitude", valid_lat),
            lon=current_data.get("longitude", valid_lon),
            current_aqi=aqi_val,
            category=category,
            threshold=effective_threshold,
            difference=difference,
            alert_state=alert_state,
            dominant_pollutant=dominant,
            timestamp=timestamp,
            health_context=health_ctx,
            recommended_action=action_text,
            data_available=True
        )

        alerts: List[AlertItem] = []

        if alert_state == "exceeded":
            loc_slug = loc_name.lower().replace(" ", "-").replace(",", "")[:16]
            alert_id = f"alt-{loc_slug}-{effective_threshold}"
            
            if alert_id not in DISMISSED_ALERT_IDS:
                msg = (
                    f"AQI in {loc_name} has reached {aqi_val} ({category}), exceeding your warning threshold of {effective_threshold}. "
                    f"Dominant pollutant is {dominant}."
                )
                alerts.append(
                    AlertItem(
                        id=alert_id,
                        city=loc_name,
                        lat=current_data.get("latitude", valid_lat),
                        lon=current_data.get("longitude", valid_lon),
                        aqi=aqi_val,
                        category=category,
                        severity=category,
                        message=msg,
                        health_context=health_ctx,
                        action=action_text,
                        threshold=effective_threshold,
                        difference=difference,
                        dominant_pollutant=dominant,
                        pollutant=dominant,
                        timestamp=timestamp,
                        dismissed=False
                    )
                )

        return AlertListResponse(alerts=alerts, evaluation=evaluation)
    except Exception as e:
        print(f"[WARN] Live alert evaluation encountered provider notice: {e}")
        return AlertListResponse(
            alerts=[],
            evaluation=AlertEvaluationStatus(
                city=target_city or "Monitored Location",
                lat=valid_lat,
                lon=valid_lon,
                current_aqi=0,
                category="Unavailable",
                threshold=effective_threshold,
                difference=0,
                alert_state="unavailable",
                dominant_pollutant="N/A",
                timestamp=datetime.datetime.utcnow().isoformat(),
                health_context="Live atmospheric monitoring telemetry is temporarily unreachable.",
                recommended_action="Check connection or retry in a few moments.",
                data_available=False
            )
        )

@router.delete(
    "/{alert_id}",
    status_code=status.HTTP_200_OK,
    summary="Dismiss Specific Alert",
    description="Marks an alert as dismissed so it no longer appears in the active list."
)
async def dismiss_alert(alert_id: str):
    clean_id = alert_id.strip()
    DISMISSED_ALERT_IDS.add(clean_id)
    return {"status": "success", "message": f"Alert {clean_id} dismissed."}
