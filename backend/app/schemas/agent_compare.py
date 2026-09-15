from typing import List, Optional, Union, Dict, Any
from pydantic import BaseModel, Field

class LocationCompareItem(BaseModel):
    name: str = Field(..., description="Location/city name")
    lat: Optional[float] = Field(None, description="Latitude (-90 to 90)")
    lon: Optional[float] = Field(None, description="Longitude (-180 to 180)")
    country: Optional[str] = Field(None, description="Country name/code")

class CityCompareRequest(BaseModel):
    cities: Optional[List[str]] = Field(None, min_length=2, max_length=3, description="List of 2 to 3 city names")
    locations: Optional[List[LocationCompareItem]] = Field(None, min_length=2, max_length=3, description="List of 2 to 3 location objects with coordinates")
    health_profile: str = Field("none", description="User health profile")

class CityCompareSummary(BaseModel):
    city: str
    lat: Optional[float] = None
    lon: Optional[float] = None
    country: Optional[str] = None
    aqi_value: int
    aqi_category: str
    dominant_pollutant: str
    recommendation: str
    pm25: Optional[float] = None
    pm10: Optional[float] = None
    o3: Optional[float] = None
    no2: Optional[float] = None
    so2: Optional[float] = None
    co: Optional[float] = None
    timestamp: Optional[str] = None

class PollutantDifference(BaseModel):
    pollutant: str
    unit: str
    city_a_name: str
    city_a_val: float
    city_b_name: str
    city_b_val: float
    difference: float
    percentage_difference: Optional[float] = None
    interpretation: str

class CityCompareResponse(BaseModel):
    comparative_insight: str = Field(..., description="Top headline comparative AI health summary")
    cities_data: List[CityCompareSummary] = Field(default_factory=list)
    winner_city: Optional[str] = Field(None, description="City with cleaner / more favorable air profile")
    why_explanation: Optional[str] = Field(None, description="Clear explanation of the atmospheric divergence")
    health_interpretation: Optional[str] = Field(None, description="Non-diagnostic health exposure reasoning")
    recommended_action: Optional[str] = Field(None, description="Actionable outdoor activity advice")
    pollutant_differences: Optional[List[PollutantDifference]] = Field(default_factory=list)
