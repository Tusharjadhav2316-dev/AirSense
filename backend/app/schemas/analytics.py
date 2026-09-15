from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class TrendPoint(BaseModel):
    date: str = Field(..., description="Date or timestamp string (YYYY-MM-DD or YYYY-MM-DD HH:MM)")
    aqi: int = Field(..., description="Raw US AQI value")
    rolling_avg: float = Field(..., description="Rolling average AQI")
    is_anomaly: bool = Field(..., description="True if AQI exceeds rolling avg by > 25%")
    pm25: Optional[float] = Field(None, description="PM2.5 concentration in µg/m³")
    pm10: Optional[float] = Field(None, description="PM10 concentration in µg/m³")
    dominant_pollutant: Optional[str] = Field(None, description="Dominant pollutant for this observation")

class TrendInsight(BaseModel):
    headline: str = Field(..., description="Top-level AI trend summary headline")
    direction: str = Field(..., description="Trend direction: 'improving', 'stable', 'worsening', or 'insufficient_data'")
    percentage_change: float = Field(0.0, description="Percentage change in AQI across the period")
    absolute_change: float = Field(0.0, description="Absolute change in AQI points")
    dominant_driver: str = Field("PM2.5", description="Primary pollutant driving the trajectory")
    health_meaning: str = Field(..., description="Non-diagnostic health interpretation of this trend")
    recommended_action: str = Field(..., description="Actionable outdoor activity advice")

class TrendSummary(BaseModel):
    average_aqi: float = Field(..., description="Average AQI over requested time range")
    highest_aqi: int = Field(..., description="Peak AQI recorded in range")
    highest_aqi_date: Optional[str] = Field(None, description="Date of peak AQI recording")
    lowest_aqi: Optional[int] = Field(None, description="Lowest AQI recorded in range")
    lowest_aqi_date: Optional[str] = Field(None, description="Date of lowest AQI recording")
    anomaly_count: int = Field(..., description="Total number of anomaly flags in range")
    average_aqi_30d: Optional[float] = Field(None, description="30-day average AQI")
    anomaly_count_30d: Optional[int] = Field(None, description="30-day anomaly count")
    days_in_good_range_30d: Optional[int] = Field(None, description="Days with AQI <= 50")
    total_observations: Optional[int] = Field(None, description="Total valid observation points")

class CalendarHeatmapItem(BaseModel):
    date: str
    aqi: int
    severity_category: str

class AQITrendResponse(BaseModel):
    city: str
    days: int
    trend: List[TrendPoint]
    calendar_heatmap: Optional[List[CalendarHeatmapItem]] = Field(default_factory=list)
    summary: TrendSummary
    insight: Optional[TrendInsight] = None
    data_available: bool = True
