from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class AlertItem(BaseModel):
    id: str = Field(..., description="Unique alert identifier")
    city: str = Field(..., description="Target location name")
    lat: Optional[float] = Field(None, description="Monitored latitude")
    lon: Optional[float] = Field(None, description="Monitored longitude")
    aqi: int = Field(..., description="Air Quality Index value at trigger time")
    category: str = Field(..., description="AQI category ('Good', 'Moderate', 'Unhealthy', etc.)")
    severity: Optional[str] = Field(None, description="Severity alias for category")
    message: str = Field(..., description="Personalized threshold alert warning message")
    health_context: Optional[str] = Field(None, description="Non-diagnostic health exposure rationale")
    action: Optional[str] = Field(None, description="Actionable precautionary advice")
    threshold: int = Field(100, description="Configured alert trigger threshold")
    difference: Optional[int] = Field(None, description="Difference between current AQI and threshold")
    dominant_pollutant: Optional[str] = Field(None, description="Dominant atmospheric pollutant")
    pollutant: Optional[str] = Field(None, description="Pollutant alias for dominant_pollutant")
    timestamp: str = Field(..., description="ISO timestamp when observation was recorded")
    dismissed: bool = Field(False, description="Whether alert has been dismissed")

class AlertEvaluationStatus(BaseModel):
    city: str
    lat: Optional[float] = None
    lon: Optional[float] = None
    current_aqi: int
    category: str
    threshold: int
    difference: int
    alert_state: str = Field(..., description="'healthy' (below), 'approaching' (within 10%), 'exceeded' (triggered), or 'unavailable'")
    dominant_pollutant: str = "PM2.5"
    timestamp: str
    health_context: str
    recommended_action: str
    data_available: bool = True

class AlertListResponse(BaseModel):
    alerts: List[AlertItem] = Field(default_factory=list)
    evaluation: Optional[AlertEvaluationStatus] = None
