from pydantic import BaseModel
from typing import Optional, Any, Dict
from datetime import datetime


class ResponseModel(BaseModel):
    status: str
    message: str
    data: Optional[Any] = None
    timestamp: datetime = datetime.now()

    class Config:
        from_attributes = True