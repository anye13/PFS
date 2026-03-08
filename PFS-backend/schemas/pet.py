from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class PetBase(BaseModel):
    name: str
    species: str
    breed: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    weight: Optional[float] = None


class PetCreate(PetBase):
    pass


class PetUpdate(BaseModel):
    name: Optional[str] = None
    species: Optional[str] = None
    breed: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    weight: Optional[float] = None


class PetInDB(PetBase):
    id: int
    owner_id: int
    avatar_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class HealthRecordBase(BaseModel):
    record_type: str  # vaccine, weight, checkup, medication
    value: str
    notes: Optional[str] = None
    record_date: str


class HealthRecordCreate(HealthRecordBase):
    pass


class HealthRecordInDB(HealthRecordBase):
    id: int
    pet_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True