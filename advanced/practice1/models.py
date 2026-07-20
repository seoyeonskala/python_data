# models.py
from pydantic import BaseModel, Field, field_validator

class Event(BaseModel):
    id: int
    user_id: int
    amount: float = Field(gt=0)  # 음수 거부
    category: str
    timestamp: str

    @field_validator('category')
    @classmethod
    def normalize_category(cls, v):
        return v.strip().lower()