from typing import List, Optional
from pydantic import BaseModel, Field

class ChatMessage(BaseModel):
    role: str = Field(..., description="Role of speaker ('user' or 'assistant')")
    content: str = Field(..., description="Message text content")

class ChatRequest(BaseModel):
    city: Optional[str] = Field("Selected Location", description="Target city or location name for environmental context")
    lat: Optional[float] = Field(None, description="Location latitude (-90 to 90)")
    lon: Optional[float] = Field(None, description="Location longitude (-180 to 180)")
    health_profile: str = Field("none", description="User health profile ('none', 'asthma', 'elderly', 'child', 'outdoor_worker')")
    message: str = Field(..., description="Free-text user question")
    conversation_history: Optional[List[ChatMessage]] = Field(default_factory=list, description="Prior conversation messages for context continuity")

class ChatResponse(BaseModel):
    response: str = Field(..., description="Conversational health guidance response grounded in WHO/EPA context")
    sources: List[str] = Field(default_factory=list, description="Titles of WHO/EPA guideline sources cited")
