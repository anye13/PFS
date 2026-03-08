from pydantic import BaseModel
from typing import Optional


class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None


class ContentGenerationRequest(BaseModel):
    prompt: str
    content_type: str  # "title", "content", "hashtags"
    length: Optional[int] = None