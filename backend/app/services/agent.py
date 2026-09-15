import asyncio
from typing import Dict, Any, Optional
from app.services.openmeteo import fetch_current_aqi
from app.rag.retriever import retrieve_guidance
from app.rag.generator import generate_recommendation
from app.services.personalization import (
    synthesize_personalized_guidance,
    normalize_health_profile,
    normalize_activity_context
)
from app.schemas.agent import AgentAdviceResponse

async def execute_agent_workflow(
    city: Optional[str] = None,
    health_profile: str = "none",
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    activity: Optional[str] = None
) -> AgentAdviceResponse:
    """
    Executes the 5-step explicit agentic workflow for AirSense using coordinates or city name.
    Personalizes health interpretation based on user health profile and optional activity context.
    """
    norm_profile = normalize_health_profile(health_profile)
    norm_activity = normalize_activity_context(activity)
    target_city = city.strip() if city and city.strip() else None
    print(f"[AIRSENSE AGENT WORKFLOW STARTED] City: '{target_city}' | Coords: ({lat}, {lon}) | Profile: '{norm_profile}' | Activity: '{norm_activity}'")

    # STEP 1 — FETCH: Live Air Quality Data by coordinates or city
    raw_data = await fetch_current_aqi(city_name=target_city, lat=lat, lon=lon)
    
    aqi_value = raw_data.get("aqi", 0)
    dominant_pollutant = raw_data.get("dominant_pollutant", "PM2.5")
    city_name = raw_data.get("city", target_city or "Selected Location")

    # STEP 2 — CHECK: Classify AQI Severity
    aqi_category = raw_data.get("category", "Good")

    aqi_data = {
        "city": city_name,
        "aqi": aqi_value,
        "category": aqi_category,
        "dominant_pollutant": dominant_pollutant
    }

    # STEP 3 — BRANCH: Good Air Quality Efficiency Shortcut (Personalized)
    if aqi_category == "Good" or aqi_value <= 50:
        rec, why = synthesize_personalized_guidance(
            aqi=aqi_value,
            category=aqi_category,
            dominant_pollutant=dominant_pollutant,
            health_profile=norm_profile,
            activity=norm_activity
        )
        return AgentAdviceResponse(
            recommendation=rec,
            why=why,
            sources=["WHO Global Air Quality Guidelines (2021)"],
            aqi_value=aqi_value,
            aqi_category=aqi_category,
            dominant_pollutant=dominant_pollutant,
            used_ai_generation=False,
            health_profile=norm_profile,
            activity=norm_activity
        )

    # STEP 4 — RETRIEVE: Vector Search WHO/EPA Chunks
    retrieved_chunks = retrieve_guidance(
        aqi_category=aqi_category,
        dominant_pollutant=dominant_pollutant,
        health_profile=norm_profile,
        top_k=3
    )

    # STEP 5 — GENERATE: Grounded Recommendation & Citations
    gen_result = await generate_recommendation(
        aqi_data=aqi_data,
        health_profile=norm_profile,
        retrieved_chunks=retrieved_chunks,
        activity=norm_activity
    )

    recommendation = gen_result.get("recommendation_sentence", "Reduce prolonged outdoor exertion.")
    why = gen_result.get("why_explanation", "Air quality index is elevated.")
    raw_sources = gen_result.get("sources", [])

    source_titles = []
    for s in raw_sources:
        if isinstance(s, dict):
            stitle = f"{s.get('title', 'WHO/EPA Guideline')} — {s.get('section', 'Guideline')}"
            source_titles.append(stitle)
        elif isinstance(s, str):
            source_titles.append(s)

    if not source_titles:
        source_titles = ["WHO Global Air Quality Guidelines (2021)"]

    return AgentAdviceResponse(
        recommendation=recommendation,
        why=why,
        sources=source_titles,
        aqi_value=aqi_value,
        aqi_category=aqi_category,
        dominant_pollutant=dominant_pollutant,
        used_ai_generation=True,
        health_profile=norm_profile,
        activity=norm_activity
    )
