import json
import re
import httpx
from typing import List, Dict, Any, Optional
from app.core.config import settings
from app.services.openmeteo import fetch_current_aqi, search_locations
from app.rag.retriever import _get_collection
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.personalization import normalize_health_profile, get_profile_pollutant_priority

CHAT_SYSTEM_PROMPT = (
    "You are AirSense AI, an empathetic, expert public health assistant for environmental air quality. "
    "Your mission is to provide accurate, grounded health guidance, outdoor safety recommendations, "
    "and pollutant explanations based strictly on real atmospheric observations and WHO/EPA standards.\n\n"
    "STRICT SAFETY & REASONING RULES:\n"
    "1. Base answers strictly on the provided real-time atmospheric data and WHO/EPA reference guidelines.\n"
    "2. Never hallucinate, guess, or fabricate numeric AQI or pollutant measurements. If data is unavailable, state so honestly.\n"
    "3. Maintain non-diagnostic, cautious health language (use 'may increase exposure', 'can aggravate symptoms', 'sensitive groups should take precautions').\n"
    "4. Highlight the dominant pollutant and practical actions (ventilation, mask usage, exercise timing).\n"
    "5. Cite supporting WHO/EPA guideline sources in the structured sources list."
)

STOP_LOCATION_WORDS = {
    "today", "tomorrow", "yesterday", "now", "right now", "currently", "tonight", "this week",
    "here", "there", "outside", "indoors", "indoor", "outdoor", "outdoors",
    "me", "my", "you", "your", "this", "that", "safe", "good", "bad", "moderate", "unhealthy",
    "asthma", "child", "elderly", "worker", "purifier", "mask", "filter", "traffic",
    "run", "running", "walk", "walking", "exercise", "workout", "pollutant", "pm2.5", "pm10", "ozone", "no2",
    "aqi", "air", "quality", "pollution", "weather", "levels", "status", "conditions",
    "advice", "precaution", "guidance", "sources", "recommendation", "recommendations",
    "home", "selected location", "current location", "city", "place", "area", "town",
    "tell", "what", "how", "why", "who", "which", "when", "where", "can", "is", "are", "about", "of", "in", "for", "at",
    "the", "a", "an", "and", "or", "to", "from", "with", "compared", "versus", "vs", "difference"
}

async def detect_explicit_location(message: str) -> Optional[Dict[str, Any]]:
    """
    Extracts explicit location mention from user query, validates it against Open-Meteo
    geocoding API, and returns the geocoded location details if found.
    Distinguishes:
      - 'tell aqi of nagpur' -> Nagpur
      - 'what is the AQI in London?' -> London
      - 'how is the air in New York?' -> New York
      - 'tell me about Tokyo' -> Tokyo
      - 'what should I avoid today?' -> None (falls back to selectedLocation)
      - 'is it safe to run outside?' -> None (falls back to selectedLocation)
    """
    clean_msg = message.strip()
    if not clean_msg:
        return None

    patterns = [
        # "tell aqi of nagpur", "aqi in london", "air quality for new york", "pollution of delhi"
        r"(?:aqi|air|air\s+quality|pollution|levels?|status|condition|weather|smog|haze)\s+(?:in|of|for|at|around|near|about)\s+([A-Za-z\s\.\-]{2,35})",
        # "in london", "of nagpur", "for tokyo", "about new york"
        r"(?:^|\s)(?:in|of|for|at|about|around|near)\s+([A-Za-z\s\.\-]{2,35})",
        # "tell me about london", "what is nagpur aqi", "how is tokyo"
        r"(?:tell|show|check|give|what\s+is|what\'?s|how\s+is|how\'?s|what\s+about)\s+(?:me\s+)?(?:the\s+)?(?:aqi|air|air\s+quality|pollution|status|condition|levels?)?\s*(?:of|in|for|at|about)?\s*([A-Za-z\s\.\-]{2,35})",
        # "nagpur aqi", "london air quality", "tokyo air"
        r"^([A-Za-z\s\.\-]{2,30})\s+(?:aqi|air|air\s+quality|pollution|weather|status)"
    ]

    candidates = []
    for pat in patterns:
        matches = re.finditer(pat, clean_msg, re.IGNORECASE)
        for m in matches:
            candidate = m.group(1).strip()
            candidate = re.sub(r"[?!.,;:\'\"()]+$", "", candidate).strip()
            candidate = re.sub(r"^[?!.,;:\'\"()]+", "", candidate).strip()
            candidate = re.sub(r"\s+(?:today|tomorrow|yesterday|now|right now|currently|please|tonight)$", "", candidate, flags=re.IGNORECASE).strip()
            if candidate and len(candidate) >= 2:
                candidates.append(candidate)

    if not candidates:
        words = clean_msg.split()
        for w in words:
            clean_w = re.sub(r"[?!.,;:\'\"()]+", "", w).strip()
            if clean_w and clean_w.lower() not in STOP_LOCATION_WORDS and len(clean_w) >= 3 and clean_w.isalpha():
                candidates.append(clean_w)

    for cand in candidates:
        cand_lower = cand.lower().strip()
        if cand_lower in STOP_LOCATION_WORDS:
            continue
        if " " in cand:
            sub_parts = cand.split()
            filtered_parts = [p for p in sub_parts if p.lower() not in STOP_LOCATION_WORDS]
            if filtered_parts:
                cand = " ".join(filtered_parts)
                cand_lower = cand.lower().strip()
                if cand_lower in STOP_LOCATION_WORDS or len(cand) < 2:
                    continue

        try:
            results = await search_locations(cand, count=1)
            if results and len(results) > 0:
                loc = results[0]
                loc_name = loc.get("name", "").lower()
                if (
                    cand_lower in loc_name or
                    loc_name in cand_lower or
                    cand_lower in loc.get("display_name", "").lower() or
                    len(results) == 1
                ):
                    return loc
        except Exception as e:
            print(f"[DEBUG] Location detection geocoding check failed for candidate '{cand}': {e}")

    return None

def _build_chat_fallback(
    message: str,
    aqi_data: Dict[str, Any],
    health_profile: str,
    retrieved_chunks: List[Dict[str, Any]]
) -> ChatResponse:
    """
    Deterministic WHO/EPA grounded fallback reasoning engine for the chat endpoint.
    Executes when LLM provider is unreachable or credits are exhausted.
    Uses actual live atmospheric data, health profile, and reference documents.
    """
    city = aqi_data.get("city", "the selected location")
    is_available = aqi_data.get("is_available", True)
    aqi = aqi_data.get("aqi")
    cat = aqi_data.get("category", "Moderate")
    pollutant = aqi_data.get("dominant_pollutant", "PM2.5")
    pm25 = aqi_data.get("pm2_5")
    profile = normalize_health_profile(health_profile)
    priority_info = get_profile_pollutant_priority(profile)

    sources = []
    seen_sources = set()
    for chunk in retrieved_chunks:
        src = chunk.get("source_name", "WHO/EPA Guideline")
        sec = chunk.get("section_title", "Guideline")
        key = f"{src} — {sec}"
        if key not in seen_sources:
            seen_sources.add(key)
            sources.append(key)

    if not sources:
        sources = ["WHO Global Air Quality Guidelines (2021)", "US EPA Air Quality Index Guidance"]

    # 1. Handle live environmental data unavailability honestly
    if not is_available or aqi is None:
        return ChatResponse(
            response=(
                f"Live atmospheric telemetry for {city} is currently unreachable. "
                "AirSense cannot confirm current AQI without authentic measurements. "
                "Under general WHO guidelines, if you observe haze or experience airway sensitivity, "
                "consider reducing prolonged outdoor exertion until telemetry updates."
            ),
            sources=sources[:2]
        )

    msg_lower = message.lower()

    # 2. Historical questions ("was air better yesterday?", "history")
    if "yesterday" in msg_lower or "past" in msg_lower or "last week" in msg_lower or "historical" in msg_lower:
        return ChatResponse(
            response=(
                f"AirSense logs observations continuously while you monitor {city}. "
                f"Current live AQI is {aqi} ({cat}). To view multi-day historical trajectories and rolling averages, "
                "check the Trends tab. We never fabricate historical measurements."
            ),
            sources=sources[:2]
        )

    # 3. Profile-Specific Pollutant Priority Questions ("which pollutant matters most for me?", "what pollutant should I care about?")
    if "which pollutant" in msg_lower or "pollutant matters" in msg_lower or "pollutant should i" in msg_lower or "pollutant is most" in msg_lower or "matter most for me" in msg_lower:
        pols = ", ".join(priority_info["primary_pollutants"])
        focus = priority_info["focus_term"]
        mitigation = priority_info["mitigation"]
        
        if profile == "none":
            resp = (
                f"For the general population in {city} (current AQI {aqi}, {cat}), {pollutant} is the dominant active pollutant. "
                f"WHO air quality guidelines monitor {pols} to evaluate cumulative long-term public health risk. "
                f"Today, standard advice is to {mitigation}."
            )
        else:
            resp = (
                f"For your selected health context ({profile.replace('_', ' ')}), the key pollutants to monitor are {pols}. "
                f"These pollutants are most relevant regarding {focus}. "
                f"In {city} today, the live dominant pollutant is {pollutant} (AQI {aqi}, {cat}). Recommended precaution: {mitigation}."
            )
        return ChatResponse(response=resp, sources=sources[:2])

    # 4. Avoidance / Specific Guidance Questions ("what should I avoid today?", "what should I avoid?")
    if "what should i avoid" in msg_lower or "should i avoid" in msg_lower or "things to avoid" in msg_lower:
        if aqi <= 50:
            resp = (
                f"In {city}, air quality is Good (AQI {aqi}, {pollutant}). "
                "You do not need to avoid normal outdoor activities today under WHO guidelines."
            )
        elif aqi <= 100:
            if profile == "asthma":
                resp = (
                    f"In {city}, AQI is {aqi} (Moderate, dominant pollutant {pollutant}). "
                    "Avoid prolonged, unpaced high-intensity cardio outdoors during peak rush hours, and keep your rescue inhaler handy."
                )
            elif profile == "outdoor_worker":
                resp = (
                    f"In {city}, AQI is {aqi} (Moderate). Avoid continuous multi-hour shifts without indoor or shaded recovery breaks."
                )
            elif profile in ("child", "elderly"):
                resp = (
                    f"In {city}, AQI is {aqi} (Moderate). Avoid sustained heavy outdoor exertion in the late afternoon when ground-level pollutants peak."
                )
            else:
                resp = (
                    f"In {city}, AQI is {aqi} (Moderate). Unusually sensitive individuals should avoid prolonged heavy outdoor exertion."
                )
        else:
            if profile == "asthma":
                resp = (
                    f"In {city}, air quality is {cat} (AQI {aqi}, {pollutant}). "
                    "Avoid all strenuous outdoor exertion, keep windows closed, avoid outdoor smoke/exhaust corridors, and run an indoor air purifier."
                )
            else:
                resp = (
                    f"In {city}, air quality is {cat} (AQI {aqi}, {pollutant}). "
                    "Avoid prolonged heavy outdoor exertion and avoid ventilating indoor spaces during peak traffic hours."
                )
        return ChatResponse(response=resp, sources=sources[:2])

    # 5. Current AQI / Status questions ("what is the AQI right now?", "how is the air?", "tell aqi of nagpur")
    if (
        "what is the aqi" in msg_lower or "current aqi" in msg_lower or "air right now" in msg_lower or
        "how is the air" in msg_lower or "tell aqi" in msg_lower or "aqi of" in msg_lower or
        "aqi in" in msg_lower or "tell me about" in msg_lower or "air quality" in msg_lower or
        "aqi for" in msg_lower or "air in" in msg_lower or "pollution in" in msg_lower or
        "pollution of" in msg_lower or "aqi" in msg_lower
    ):
        pollutant_detail = f" (PM2.5: {pm25} µg/m³)" if pm25 is not None else ""
        if aqi <= 50:
            resp = (
                f"The current air quality in {city} is Good with an AQI of {aqi}{pollutant_detail}. "
                f"Dominant pollutant is {pollutant}. Air quality meets WHO 24-hour health targets and presents little to no risk."
            )
        elif aqi <= 100:
            resp = (
                f"The current air quality in {city} is Moderate with an AQI of {aqi}{pollutant_detail}. "
                f"The primary concern is {pollutant}. Air quality is acceptable for most people, though unusually sensitive individuals may notice mild respiratory effects."
            )
        else:
            resp = (
                f"The current air quality in {city} is {cat} with an AQI of {aqi}{pollutant_detail}. "
                f"The primary driver is elevated {pollutant}. Sensitive individuals should limit prolonged outdoor exposure and keep indoor air filtered."
            )
        return ChatResponse(response=resp, sources=sources[:2])

    # 6. Activity / Running / Exercise / Walk questions ("can I go for a run?", "is it safe outside?", "long walk")
    if "safe" in msg_lower or "exercise" in msg_lower or "run" in msg_lower or "running" in msg_lower or "outside" in msg_lower or "walk" in msg_lower or "workout" in msg_lower:
        if aqi <= 50:
            resp = (
                f"Yes, outdoor activity and running are completely safe in {city} right now! "
                f"The AQI is {aqi} (Good), meeting clean air benchmarks under WHO and EPA standards."
            )
        elif aqi <= 100:
            if profile == "asthma":
                resp = (
                    f"Outdoor activity or walking in {city} is acceptable, but caution is advised for asthma (AQI {aqi}, Moderate). "
                    f"The primary pollutant is {pollutant}. Consider a lower-intensity workout and keep your rescue inhaler accessible."
                )
            elif profile in ("elderly", "child"):
                resp = (
                    f"In {city}, air quality is Moderate (AQI {aqi}, {pollutant}). "
                    "Outdoor play and walks are fine for most, but consider taking regular breaks if strenuous activity is planned."
                )
            elif profile == "outdoor_worker":
                resp = (
                    f"In {city}, AQI is currently {aqi} (Moderate). For prolonged outdoor labor shifts, "
                    "stay hydrated and take rest breaks in well-ventilated or indoor areas during peak midday hours."
                )
            else:
                resp = (
                    f"Outdoor exercise is acceptable for most people in {city} today (AQI {aqi}, Moderate, dominant pollutant {pollutant}). "
                    "Unusually sensitive individuals should monitor for coughing or shortness of breath."
                )
        else:
            if profile == "asthma":
                resp = (
                    f"Outdoor running or prolonged walks are not recommended in {city} right now. "
                    f"AQI is {aqi} ({cat}) due to elevated {pollutant}, which can trigger airway inflammation. "
                    "Move workouts indoors and run a HEPA air cleaner."
                )
            else:
                resp = (
                    f"Strenuous outdoor exercise is not recommended in {city} right now. "
                    f"The AQI is {aqi} ({cat}) with elevated {pollutant}. Consider exercising indoors until atmospheric dispersion improves."
                )
        return ChatResponse(response=resp, sources=sources[:2])

    # 7. Causal / Pollutant Explanations ("why is the air bad?", "what is PM2.5?", "what causes this?")
    if "why" in msg_lower or "bad" in msg_lower or "cause" in msg_lower or "pm2.5" in msg_lower or "pm10" in msg_lower or "ozone" in msg_lower or "no2" in msg_lower or "pollutant" in msg_lower or "concerning" in msg_lower:
        resp = (
            f"The air quality in {city} currently stands at AQI {aqi} ({cat}). "
            f"The primary factor is {pollutant}. Fine particulates and combustion byproducts can enter the respiratory tract, "
            "as outlined in WHO Air Quality Guidelines, causing temporary oxidative stress and airway reactivity."
        )
        return ChatResponse(response=resp, sources=sources[:2])

    # 8. Precautions / Health profile specific questions
    if "precaution" in msg_lower or "protect" in msg_lower or "mask" in msg_lower or "asthma" in msg_lower or "kid" in msg_lower:
        if aqi <= 50:
            resp = f"Air quality in {city} is Good (AQI {aqi}). No special precautions are necessary today under WHO/EPA guidance."
        elif aqi <= 100:
            resp = (
                f"For {city} (AQI {aqi}, Moderate), standard precautions include keeping high-intensity exertion moderate "
                "and keeping windows closed during heavy traffic rush hours if living near major roadways."
            )
        else:
            resp = (
                f"Recommended precautions for {city} (AQI {aqi}, {cat}): "
                "1. Keep windows closed during peak pollution hours. "
                "2. Utilize an indoor HEPA air filtration unit. "
                "3. Sensitive individuals (asthma, children, elderly) should avoid prolonged outdoor exposure. "
                "4. If outdoor activity is unavoidable, consider a well-fitted N95/FFP2 respirator."
            )
        return ChatResponse(response=resp, sources=sources[:2])

    # 9. General fallback response
    resp = (
        f"In {city}, the air quality is currently {cat} with an AQI of {aqi} (dominant pollutant: {pollutant}). "
        f"Based on WHO and EPA guidelines for {profile if profile != 'none' else 'general population'} health context, "
        "adjust your outdoor exertion and ventilation according to current conditions."
    )
    return ChatResponse(response=resp, sources=sources[:2])

async def process_chat_message(payload: ChatRequest) -> ChatResponse:
    """
    Executes the conversational RAG chat pipeline.
    Grounds free-text user questions in:
    1. Explicitly requested city coordinates OR Selected Location coordinates
    2. Live Open-Meteo atmospheric readings for those exact coordinates
    3. User health profile context
    4. Retrieved WHO/EPA guideline chunks
    5. Conversational history
    """
    city = payload.city.strip() if payload.city and payload.city.strip() else None
    health_profile = payload.health_profile.strip() if payload.health_profile else "none"
    message = payload.message.strip()

    # 0. Check for explicit location intent in user message
    explicit_loc = await detect_explicit_location(message)
    if explicit_loc:
        target_city = explicit_loc["name"]
        target_lat = explicit_loc["latitude"]
        target_lon = explicit_loc["longitude"]
    else:
        target_city = city or "Selected Location"
        target_lat = payload.lat
        target_lon = payload.lon

    # 1. Fetch live AQI context for the resolved target coordinates/city
    is_available = True
    raw_aqi = {}
    try:
        raw_aqi = await fetch_current_aqi(city_name=target_city, lat=target_lat, lon=target_lon)
        aqi_data = {
            "city": raw_aqi.get("city", target_city),
            "aqi": raw_aqi.get("aqi"),
            "category": raw_aqi.get("category", "Good"),
            "dominant_pollutant": raw_aqi.get("dominant_pollutant", "PM2.5"),
            "pm2_5": raw_aqi.get("pollutants", {}).get("pm2_5"),
            "is_available": True
        }
    except Exception as e:
        print(f"[WARN] Chat live AQI lookup error ({target_city}, lat={target_lat}, lon={target_lon}): {e}")
        is_available = False
        aqi_data = {
            "city": target_city,
            "aqi": None,
            "category": "Unavailable",
            "dominant_pollutant": None,
            "pm2_5": None,
            "is_available": False
        }

    # 2. Vector search ChromaDB using the free-text user message
    collection = _get_collection()
    retrieved_chunks = []
    if collection is not None:
        try:
            search_query = f"{message} (Health profile: {health_profile}, AQI Category: {aqi_data['category']})"
            results = collection.query(
                query_texts=[search_query],
                n_results=3,
                include=["documents", "metadatas", "distances"]
            )

            if results and results.get("documents") and len(results["documents"]) > 0:
                docs = results["documents"][0]
                metas = results["metadatas"][0]
                for i in range(len(docs)):
                    retrieved_chunks.append({
                        "source_name": metas[i].get("source_name", "WHO/EPA Guideline"),
                        "section_title": metas[i].get("section_title", "Guideline"),
                        "content": docs[i]
                    })
        except Exception as e:
            print(f"[WARN] Chat vector search query fallback: {e}")

    # If ChromaDB was empty or offline, use verified fallback WHO/EPA guidance
    if not retrieved_chunks:
        retrieved_chunks = [
            {
                "source_name": "WHO Global Air Quality Guidelines (2021)",
                "section_title": "Particulate Matter Exposure Limits",
                "content": "WHO recommends 24-hour PM2.5 concentrations not exceed 15 µg/m³. Prolonged exposure triggers respiratory and cardiovascular strain."
            },
            {
                "source_name": "US EPA Air Quality Index Guidance",
                "section_title": "Health Cautionary Statements",
                "content": "AQI 51-100: Unusually sensitive people should consider reducing prolonged or heavy outdoor exertion. AQI 101+: Sensitive groups reduce outdoor time."
            }
        ]

    # 3. Check OpenRouter API key
    api_key = (settings.OPENROUTER_API_KEY or settings.LLM_API_KEY or "").strip()
    if not api_key:
        return _build_chat_fallback(message, aqi_data, health_profile, retrieved_chunks)

    # Build conversation context string
    context_str = "\n\n".join([
        f"--- SOURCE: {c['source_name']} ({c['section_title']}) ---\n{c['content']}"
        for c in retrieved_chunks
    ])

    history_msgs = []
    if payload.conversation_history:
        for m in payload.conversation_history[-4:]:
            role = "user" if m.role == "user" else "assistant"
            history_msgs.append({"role": role, "content": m.content[:500]})

    env_desc = (
        f"City: {aqi_data['city']}, AQI: {aqi_data['aqi']} ({aqi_data['category']}), "
        f"Dominant Pollutant: {aqi_data['dominant_pollutant']}"
        if is_available and aqi_data['aqi'] is not None else
        f"City: {aqi_data['city']} (Live AQI telemetry temporarily unavailable)"
    )

    user_prompt = (
        f"CURRENT ENVIRONMENT:\n{env_desc}\n"
        f"User Health Profile: {health_profile}\n\n"
        f"RETRIEVED WHO/EPA GUIDELINE CONTEXT:\n{context_str}\n\n"
        f"USER QUESTION: \"{message}\"\n\n"
        f"TASK:\n"
        f"Respond in valid JSON with this format:\n"
        f"{{\n"
        f'  "response": "<direct conversational answer grounded in facts, non-diagnostic>",\n'
        f'  "sources": ["<source title 1>", "<source title 2>"]\n'
        f"}}\n"
    )

    messages_payload = [{"role": "system", "content": CHAT_SYSTEM_PROMPT}]
    messages_payload.extend(history_msgs)
    messages_payload.append({"role": "user", "content": user_prompt})

    openrouter_url = f"{settings.OPENROUTER_BASE_URL.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://airsense.app",
        "X-Title": "AirSense Conversational Health Chat"
    }
    body = {
        "model": settings.LLM_MODEL,
        "messages": messages_payload,
        "max_tokens": 400,
        "temperature": 0.3
    }

    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            res = await client.post(openrouter_url, headers=headers, json=body)
            res.raise_for_status()
            data = res.json()
            choices = data.get("choices", [])
            if choices and choices[0].get("message", {}).get("content"):
                raw_text = choices[0]["message"]["content"].strip()
                if raw_text.startswith("```json"):
                    raw_text = raw_text[7:]
                if raw_text.endswith("```"):
                    raw_text = raw_text[:-3]
                raw_text = raw_text.strip()
                
                parsed = json.loads(raw_text)
                return ChatResponse(
                    response=parsed.get("response", raw_text),
                    sources=parsed.get("sources", ["WHO Global Air Quality Guidelines (2021)"])
                )
    except Exception as e:
        print(f"[WARN] OpenRouter chat API notice ({e}). Utilizing grounded WHO/EPA chat fallback.")
        return _build_chat_fallback(message, aqi_data, health_profile, retrieved_chunks)

    return _build_chat_fallback(message, aqi_data, health_profile, retrieved_chunks)
