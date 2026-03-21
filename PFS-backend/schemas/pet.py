from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, date


class PetBase(BaseModel):
    name: str
    species: str
    breed: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    weight: Optional[float] = None
    birthday: Optional[date] = None
    is_neutered: bool = False


class PetCreate(PetBase):
    pass


class PetUpdate(BaseModel):
    name: Optional[str] = None
    species: Optional[str] = None
    breed: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    weight: Optional[float] = None
    birthday: Optional[date] = None
    is_neutered: Optional[bool] = None
    avatar_url: Optional[str] = None


class PetInDB(PetBase):
    id: int
    owner_id: int
    avatar_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PetPhotoBase(BaseModel):
    photo_url: str
    description: Optional[str] = None
    is_primary: bool = False


class PetPhotoCreate(PetPhotoBase):
    pass


class PetPhotoInDB(PetPhotoBase):
    id: int
    pet_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class HealthRecordBase(BaseModel):
    record_type: str  # vaccine, weight, checkup, medication
    value: str
    notes: Optional[str] = None
    record_date: datetime
    next_reminder_date: Optional[date] = None


class HealthRecordCreate(HealthRecordBase):
    pass


class HealthRecordInDB(HealthRecordBase):
    id: int
    pet_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True