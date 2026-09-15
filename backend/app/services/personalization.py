"""
================================================================================
AIRSENSE — PERSONALIZATION & HEALTH PROFILE REASONING ENGINE
================================================================================
Centralized, deterministic reasoning factors for personalizing environmental health
guidance across Dashboard, Chat, Trends, Compare, and Alerts.

STRICT PRINCIPLES:
1. Atmospheric measurements (AQI, PM2.5, NO2, etc.) MUST NEVER be modified.
2. User alert thresholds MUST NEVER be silently changed.
3. Health reasoning is NON-DIAGNOSTIC and evidence-grounded in WHO/EPA standards.
4. Canonical profiles: 'none', 'asthma', 'elderly', 'child', 'outdoor_worker'.
5. Optional activities: 'rest', 'walk', 'exercise', 'outdoor_work'.
================================================================================
"""

from typing import Dict, Any, Optional, Tuple
from app.models.user import HealthProfileEnum

VALID_HEALTH_PROFILES = {
    HealthProfileEnum.NONE.value: "General Population",
    HealthProfileEnum.ASTHMA.value: "Asthma / Respiratory Sensitivity",
    HealthProfileEnum.ELDERLY.value: "Older Adult",
    HealthProfileEnum.CHILD.value: "Child / Developing Lungs",
    HealthProfileEnum.OUTDOOR_WORKER.value: "Outdoor Worker"
}

VALID_ACTIVITIES = {
    "rest": "Indoor / Low Exertion",
    "walk": "Walking / Light Activity",
    "exercise": "Running / High-Intensity Exercise",
    "outdoor_work": "Prolonged Outdoor Labor"
}

def normalize_health_profile(raw_profile: Optional[str]) -> str:
    """Normalizes and validates health profile string against canonical enum."""
    if not raw_profile:
        return HealthProfileEnum.NONE.value
    cleaned = raw_profile.strip().lower()
    if cleaned in VALID_HEALTH_PROFILES:
        return cleaned
    return HealthProfileEnum.NONE.value

def normalize_activity_context(raw_activity: Optional[str]) -> Optional[str]:
    """Normalizes and validates activity context string."""
    if not raw_activity:
        return None
    cleaned = raw_activity.strip().lower()
    if cleaned in VALID_ACTIVITIES:
        return cleaned
    return None

def get_profile_pollutant_priority(health_profile: str) -> Dict[str, Any]:
    """Returns priority pollutants and physiological focus for the profile."""
    prof = normalize_health_profile(health_profile)
    
    if prof == "asthma":
        return {
            "primary_pollutants": ["PM2.5", "O3", "PM10", "SO2"],
            "focus_term": "airway reactivity and bronchospasm susceptibility",
            "mitigation": "keep rescue medication accessible and limit strenuous exertion"
        }
    elif prof == "elderly":
        return {
            "primary_pollutants": ["PM2.5", "NO2", "O3"],
            "focus_term": "cardiovascular workload and respiratory efficiency",
            "mitigation": "schedule outdoor errands during lower-pollution windows"
        }
    elif prof == "child":
        return {
            "primary_pollutants": ["PM2.5", "O3", "NO2"],
            "focus_term": "developing lung tissue and higher breathing rate relative to body size",
            "mitigation": "shift strenuous outdoor sports indoors during peak pollution"
        }
    elif prof == "outdoor_worker":
        return {
            "primary_pollutants": ["PM2.5", "PM10", "CO", "NO2"],
            "focus_term": "cumulative daily occupational inhalation dose",
            "mitigation": "take periodic indoor recovery breaks away from traffic exhaust"
        }
    else:
        return {
            "primary_pollutants": ["PM2.5", "PM10", "O3", "NO2"],
            "focus_term": "general population respiratory comfort and safe long-term exposure limits",
            "mitigation": "follow standard outdoor precautions based on AQI category"
        }

def synthesize_personalized_guidance(
    aqi: int,
    category: str,
    dominant_pollutant: str,
    health_profile: str = "none",
    activity: Optional[str] = None
) -> Tuple[str, str]:
    """
    Synthesizes a grounded (recommendation, why_explanation) pair based on:
    - Real environmental severity (AQI & dominant pollutant)
    - Health profile context
    - Activity / exposure context
    """
    prof = normalize_health_profile(health_profile)
    act = normalize_activity_context(activity)
    dominant = dominant_pollutant or "PM2.5"

    # 1. GOOD AIR QUALITY (AQI <= 50)
    if aqi <= 50 or category == "Good":
        if act == "exercise":
            rec = "Air quality is optimal for outdoor running and high-intensity workouts."
        elif act == "outdoor_work":
            rec = "Air quality is clean and favorable for full outdoor work shifts."
        elif act == "walk":
            rec = "Conditions are ideal for walking and spending time outdoors."
        else:
            rec = "Air quality is good — no special health precautions needed today."

        if prof == "asthma":
            why = f"Fine particulate ({dominant}) concentrations meet WHO safe guidelines, posing minimal bronchial irritation risk."
        elif prof in ("elderly", "child"):
            why = "Pollutant concentrations are well within WHO health-protective thresholds for sensitive age groups."
        elif prof == "outdoor_worker":
            why = "Baseline atmospheric pollutants are low, supporting safe extended outdoor shifts."
        else:
            why = "Atmospheric pollutant levels comply with WHO and EPA 24-hour clean air benchmarks."

        return rec, why

    # 2. MODERATE AIR QUALITY (AQI 51 - 100)
    if aqi <= 100 or category == "Moderate":
        if prof == "asthma":
            if act == "exercise":
                rec = f"Moderate air quality ({dominant}). Consider moderate-intensity workouts and keep your rescue inhaler handy."
            elif act == "outdoor_work":
                rec = f"For prolonged outdoor labor, stay hydrated and monitor for early coughing or shortness of breath."
            else:
                rec = f"Air quality is moderate. Sensitive individuals may want to limit prolonged strenuous outdoor exertion."
            why = f"Elevated {dominant} (AQI {aqi}) can trigger mild airway sensitivity in people with respiratory conditions."

        elif prof == "elderly":
            if act == "exercise":
                rec = "Consider lighter physical exertion or early morning outdoor walks while pollution is lowest."
            elif act == "walk":
                rec = "Outdoor walks are generally fine; take rest breaks if you notice throat dryness or fatigue."
            else:
                rec = "Air quality is acceptable. Older adults with underlying heart or lung conditions should monitor comfort."
            why = f"Moderate concentrations of {dominant} may slightly elevate cardiovascular stress during sustained exertion."

        elif prof == "child":
            if act == "exercise":
                rec = "Outdoor recreation and school sports are acceptable; ensure adequate hydration and rest intervals."
            else:
                rec = "Conditions are acceptable for active play, with scheduled indoor breaks during peak afternoon hours."
            why = f"Children inhale more air per pound of body weight, absorbing a higher relative dose of {dominant}."

        elif prof == "outdoor_worker":
            if act == "outdoor_work":
                rec = "For full-day outdoor shifts, take scheduled rest breaks in well-ventilated or indoor spaces."
            else:
                rec = "Air quality is moderate. Plan periodic indoor breaks if your daily outdoor exposure exceeds several hours."
            why = f"Continuous multi-hour occupational exposure increases cumulative {dominant} inhalation dose."

        else:  # General
            if act == "exercise":
                rec = "Outdoor exercise is acceptable for most people; sensitive individuals should observe how they feel."
            elif act == "outdoor_work":
                rec = "Routine outdoor work is suitable under current atmospheric conditions."
            else:
                rec = "Air quality is acceptable for most individuals. Unusually sensitive individuals should monitor outdoor symptoms."
            why = f"Pollutant levels ({dominant}) are within EPA acceptable ranges, though slightly above ideal WHO guideline levels."

        return rec, why

    # 3. UNHEALTHY FOR SENSITIVE GROUPS (AQI 101 - 150)
    if aqi <= 150 or category == "Unhealthy for Sensitive Groups":
        if prof == "asthma":
            if act == "exercise":
                rec = "Move strenuous exercise indoors and keep fast-acting respiratory medication close at hand."
            elif act == "outdoor_work":
                rec = "Wear a well-fitted protective mask (N95/FFP2) and take frequent indoor recovery breaks during work."
            else:
                rec = "Reduce prolonged or heavy outdoor exertion, keep windows closed, and filter indoor air."
            why = f"Elevated {dominant} (AQI {aqi}) exceeds health-protective thresholds and can exacerbate airway inflammation."

        elif prof == "elderly":
            if act == "exercise":
                rec = "Substitute outdoor exercise with indoor stretching or gentle walking in a filtered environment."
            else:
                rec = "Limit prolonged outdoor exposure and keep indoor living areas clean and well-filtered."
            why = f"Particulate levels (AQI {aqi}) increase cardiopulmonary workload for older adults."

        elif prof == "child":
            if act == "exercise":
                rec = "Move active school sports and strenuous playground games indoors until air quality improves."
            else:
                rec = "Limit extended outdoor playtime and keep windows closed during heavy traffic hours."
            why = f"Developing respiratory systems are particularly vulnerable to elevated concentrations of {dominant}."

        elif prof == "outdoor_worker":
            if act == "outdoor_work":
                rec = "Wear appropriate particulate protection (N95/FFP2) and rotate indoor duties to reduce cumulative exposure."
            else:
                rec = "Minimize prolonged heavy exertion outdoors and utilize indoor break areas away from exhaust."
            why = f"Occupational exposure to AQI {aqi} ({dominant}) significantly increases daily particulate absorption."

        else:  # General
            if act == "exercise":
                rec = "Consider reducing prolonged or intense outdoor exercise, or schedule workouts for earlier in the day."
            else:
                rec = "Sensitive groups should reduce prolonged outdoor exertion; general population should observe symptoms."
            why = f"{dominant} concentrations exceed WHO 24-hour exposure targets, posing elevated risk for sensitive individuals."

        return rec, why

    # 4. UNHEALTHY / VERY UNHEALTHY / HAZARDOUS (AQI > 150)
    if prof == "asthma":
        rec = "Avoid all outdoor exertion, keep windows sealed, run a HEPA air cleaner, and follow your asthma action plan."
        why = f"Severe {dominant} pollution (AQI {aqi}) poses acute respiratory risks and can trigger asthma flare-ups under WHO/EPA standards."
    elif prof == "elderly":
        rec = "Stay indoors in clean, filtered air, avoid physical strain, and seek medical advice if experiencing chest tightness."
        why = f"High concentrations of {dominant} (AQI {aqi}) significantly elevate cardiovascular strain in older adults."
    elif prof == "child":
        rec = "Keep children indoors with air filtration active, avoid outdoor sports, and ensure windows remain closed."
        why = f"Hazardous particulate levels (AQI {aqi}) pose serious risks of acute irritation to developing respiratory systems."
    elif prof == "outdoor_worker":
        rec = "Mandate respiratory protection (N95/FFP2), minimize strenuous physical labor outdoors, and take indoor recovery breaks."
        why = f"High occupational exposure to {dominant} (AQI {aqi}) leads to heavy cumulative lung burden over full shifts."
    else:  # General
        rec = "Avoid prolonged or heavy outdoor exertion, keep windows closed, and filter indoor air."
        why = f"Elevated {dominant} (AQI {aqi}) exceeds safe public health standards for the entire population."

    return rec, why
