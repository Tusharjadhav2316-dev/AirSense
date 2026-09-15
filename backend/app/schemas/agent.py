from typing import List, Optional
from pydantic import BaseModel, Field

class AgentAdviceRequest(BaseModel):
    city: Optional[str] = Field("Selected Location", description="Target city name (e.g., 'Pune', 'Delhi', 'London')")
    lat: Optional[float] = Field(None, description="Target location latitude (-90 to 90)")
    lon: Optional[float] = Field(None, description="Target location longitude (-180 to 180)")
    health_profile: str = Field("none", description="Health profile ('none', 'asthma', 'elderly', 'child', 'outdoor_worker')")
    activity: Optional[str] = Field(None, description="Activity context ('rest', 'walk', 'exercise', 'outdoor_work')")

class AgentAdviceResponse(BaseModel):
    recommendation: str = Field(..., description="Actionable personalized recommendation")
    why: str = Field(..., description="WHO/EPA-grounded explanation for the recommendation")
    sources: List[str] = Field(default_factory=list, description="Titles of WHO/EPA guideline sources cited")
    aqi_value: int = Field(..., description="Current US Air Quality Index (AQI) value")
    aqi_category: str = Field(..., description="AQI category ('Good', 'Moderate', 'Unhealthy', etc.)")
    dominant_pollutant: str = Field(..., description="Dominant air pollutant (e.g., 'PM2.5', 'PM10', 'O3')")
    used_ai_generation: bool = Field(..., description="True if RAG + LLM was executed; False if Good-AQI shortcut was taken")
    health_profile: Optional[str] = Field(None, description="Active health profile evaluated")
    activity: Optional[str] = Field(None, description="Active activity context evaluated")

