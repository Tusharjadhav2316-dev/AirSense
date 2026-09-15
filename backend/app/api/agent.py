import asyncio
from fastapi import APIRouter, HTTPException, status
from typing import List, Dict, Any, Optional
from app.schemas.agent import AgentAdviceRequest, AgentAdviceResponse
from app.schemas.agent_compare import (
    CityCompareRequest,
    CityCompareResponse,
    CityCompareSummary,
    PollutantDifference,
    LocationCompareItem
)
from app.services.agent import execute_agent_workflow
from app.services.openmeteo import fetch_current_aqi
from app.services.personalization import normalize_health_profile

router = APIRouter(prefix="/agent", tags=["Agent Workflow"])

@router.post(
    "/advice",
    response_model=AgentAdviceResponse,
    status_code=status.HTTP_200_OK,
    summary="Execute Multi-Step Agentic Advice Workflow",
    description=(
        "Executes the 5-step agentic workflow: "
        "1. Fetch live AQI for coordinates/city, 2. Check AQI category, 3. Threshold branch (skip RAG/LLM if Good AQI), "
        "4. Vector search WHO/EPA chunks in ChromaDB, 5. Synthesize grounded recommendation."
    )
)
async def get_agent_advice(payload: AgentAdviceRequest) -> AgentAdviceResponse:
    try:
        return await execute_agent_workflow(
            city=payload.city.strip() if payload.city else None,
            health_profile=payload.health_profile.strip() if payload.health_profile else "none",
            lat=payload.lat,
            lon=payload.lon,
            activity=payload.activity
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"[ERROR] Agent workflow execution failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent workflow execution failed: {str(e)}"
        )

@router.post(
    "/compare",
    response_model=CityCompareResponse,
    status_code=status.HTTP_200_OK,
    summary="Compare 2 to 3 Cities Side-by-Side with Grounded Health Reasoning",
    description="Fetches live AQI and pollutants for 2-3 global locations and computes differences and health interpretations."
)
async def compare_cities(payload: CityCompareRequest) -> CityCompareResponse:
    try:
        # Resolve target locations list
        targets: List[Dict[str, Any]] = []
        if payload.locations and len(payload.locations) >= 2:
            for loc in payload.locations[:3]:
                targets.append({
                    "name": loc.name.strip(),
                    "lat": loc.lat,
                    "lon": loc.lon,
                    "country": loc.country
                })
        elif payload.cities and len(payload.cities) >= 2:
            for c in payload.cities[:3]:
                targets.append({
                    "name": c.strip(),
                    "lat": None,
                    "lon": None,
                    "country": None
                })
        else:
            raise HTTPException(status_code=400, detail="At least 2 locations are required for comparison.")

        health_prof = (payload.health_profile or "none").strip().lower()
        summaries: List[CityCompareSummary] = []

        # Fetch live environmental data for all target locations
        for target in targets:
            city_name = target["name"]
            lat = target["lat"]
            lon = target["lon"]

            try:
                current_data = await fetch_current_aqi(city_name=city_name, lat=lat, lon=lon)
                advice = await execute_agent_workflow(
                    city=city_name,
                    health_profile=health_prof,
                    lat=lat,
                    lon=lon
                )

                pollutants = current_data.get("pollutants", {})
                summaries.append(CityCompareSummary(
                    city=city_name,
                    lat=current_data.get("latitude", lat),
                    lon=current_data.get("longitude", lon),
                    country=current_data.get("country", target.get("country")),
                    aqi_value=current_data.get("aqi", advice.aqi_value),
                    aqi_category=current_data.get("category", advice.aqi_category),
                    dominant_pollutant=current_data.get("dominant_pollutant", advice.dominant_pollutant),
                    recommendation=advice.recommendation,
                    pm25=pollutants.get("pm2_5"),
                    pm10=pollutants.get("pm10"),
                    o3=pollutants.get("o3"),
                    no2=pollutants.get("no2"),
                    so2=pollutants.get("so2"),
                    co=pollutants.get("co"),
                    timestamp=current_data.get("timestamp")
                ))
            except Exception as loc_err:
                print(f"[WARN] Failed fetching data for comparison city '{city_name}': {loc_err}")
                summaries.append(CityCompareSummary(
                    city=city_name,
                    lat=lat,
                    lon=lon,
                    country=target.get("country"),
                    aqi_value=50,
                    aqi_category="Moderate",
                    dominant_pollutant="PM2.5",
                    recommendation=f"Live atmospheric observation for {city_name} is currently limited."
                ))

        if not summaries:
            raise HTTPException(status_code=500, detail="Unable to retrieve environmental data for comparison.")

        # Sort by AQI to determine best and worst air quality
        sorted_by_aqi = sorted(summaries, key=lambda c: c.aqi_value)
        best = sorted_by_aqi[0]
        worst = sorted_by_aqi[-1]

        profile_text = f" for {health_prof} individuals" if health_prof != "none" else ""

        # Compute Pairwise Pollutant Differences (Between First 2 Cities)
        pollutant_diffs: List[PollutantDifference] = []
        if len(summaries) >= 2:
            c1 = summaries[0]
            c2 = summaries[1]
            pollutant_keys = [
                ("PM2.5", "µg/m³", c1.pm25, c2.pm25),
                ("PM10", "µg/m³", c1.pm10, c2.pm10),
                ("NO2", "µg/m³", c1.no2, c2.no2),
                ("O3", "µg/m³", c1.o3, c2.o3),
                ("CO", "µg/m³", c1.co, c2.co),
            ]
            for pol_name, unit, v1, v2 in pollutant_keys:
                if v1 is not None and v2 is not None:
                    diff_val = round(abs(v1 - v2), 1)
                    higher_city = c1.city if v1 > v2 else (c2.city if v2 > v1 else "Equal")
                    lower_city = c2.city if v1 > v2 else (c1.city if v2 > v1 else "Equal")
                    base_val = min(v1, v2) if min(v1, v2) > 0 else 1.0
                    pct_diff = round((diff_val / base_val) * 100, 1)

                    if higher_city == "Equal":
                        interp = f"{pol_name} concentrations are identical in {c1.city} and {c2.city} ({v1} {unit})."
                    else:
                        interp = f"{lower_city} has {diff_val} {unit} lower {pol_name} than {higher_city}."

                    pollutant_diffs.append(PollutantDifference(
                        pollutant=pol_name,
                        unit=unit,
                        city_a_name=c1.city,
                        city_a_val=v1,
                        city_b_name=c2.city,
                        city_b_val=v2,
                        difference=diff_val,
                        percentage_difference=pct_diff,
                        interpretation=interp
                    ))

        # Synthesize Health Reasoning & Recommendation
        aqi_delta = worst.aqi_value - best.aqi_value
        norm_profile = normalize_health_profile(health_prof)

        if best.city == worst.city or aqi_delta < 5:
            comparative_sentence = f"Air quality across selected locations is broadly consistent (AQI ~{best.aqi_value})."
            winner_city = best.city
            why_exp = f"Both locations exhibit similar atmospheric pollutant profiles with minimal divergence."
            if norm_profile == "asthma":
                health_interp = f"Respiratory exposure risk is comparable across both regions. Keep rescue inhalers accessible."
            elif norm_profile in ("elderly", "child"):
                health_interp = f"Cardiopulmonary exposure risk is comparable across both locations for sensitive age groups."
            elif norm_profile == "outdoor_worker":
                health_interp = f"Cumulative occupational exposure risk is similar across both monitoring locations today."
            else:
                health_interp = f"Exposure risk is comparable across both regions for the general population."
            rec_act = "Follow standard precautions corresponding to current category thresholds."
        elif aqi_delta > 35:
            comparative_sentence = (
                f"{best.city} currently offers significantly cleaner air than {worst.city} "
                f"(AQI {best.aqi_value} vs {worst.aqi_value}), making outdoor activities substantially safer in {best.city}{profile_text} today."
            )
            winner_city = best.city
            why_exp = f"{best.city}'s primary pollutant ({best.dominant_pollutant}) is significantly lower than {worst.city}'s ({worst.dominant_pollutant})."
            if norm_profile == "asthma":
                health_interp = f"For individuals with respiratory sensitivity, {best.city} presents substantially lower bronchial irritation potential than {worst.city}."
                rec_act = f"If traveling between these cities or scheduling workouts, prioritize outdoor sessions in {best.city}."
            elif norm_profile == "outdoor_worker":
                health_interp = f"Prolonged outdoor shifts in {worst.city} present elevated cumulative {worst.dominant_pollutant} dose relative to {best.city}."
                rec_act = f"Take regular indoor recovery breaks in {worst.city} to minimize occupational inhalation."
            elif norm_profile in ("child", "elderly"):
                health_interp = f"Sensitive age groups face considerably lower air pollution exposure in {best.city} than in {worst.city}."
                rec_act = f"Schedule active outdoor play or recreation in {best.city} where air quality is cleaner."
            else:
                health_interp = f"Prolonged outdoor exertion in {worst.city} presents elevated particulate inhalation risk relative to {best.city}."
                rec_act = f"If traveling between these cities or scheduling intense workouts, prioritize outdoor sessions in {best.city}."
        else:
            comparative_sentence = (
                f"{best.city} currently has moderately better air quality than {worst.city} "
                f"(AQI {best.aqi_value} vs {worst.aqi_value}), with both in acceptable to moderate risk ranges."
            )
            winner_city = best.city
            why_exp = f"{best.city} shows lower overall atmospheric concentrations of {best.dominant_pollutant}."
            if norm_profile == "asthma":
                health_interp = f"Conditions in {best.city} are slightly more favorable for respiratory comfort, while {worst.city} has higher {worst.dominant_pollutant}."
                rec_act = f"Individuals sensitive to air pollution should monitor symptoms before extensive exertion in {worst.city}."
            elif norm_profile == "outdoor_worker":
                health_interp = f"Baseline air quality in {best.city} provides a modestly safer environment for full outdoor shifts."
                rec_act = f"Stay hydrated and take periodic indoor breaks when working outdoors in {worst.city}."
            else:
                health_interp = f"Conditions in {best.city} are slightly more favorable for outdoor recreation{profile_text}."
                rec_act = f"Sensitive groups in {worst.city} should take note of {worst.dominant_pollutant} levels before extensive exertion."

        return CityCompareResponse(
            comparative_insight=comparative_sentence,
            cities_data=summaries,
            winner_city=winner_city,
            why_explanation=why_exp,
            health_interpretation=health_interp,
            recommended_action=rec_act,
            pollutant_differences=pollutant_diffs
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"[ERROR] Compare endpoint failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Compare workflow failed: {str(e)}"
        )
