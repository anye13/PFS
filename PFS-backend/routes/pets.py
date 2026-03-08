from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional

# 分别导入所需的模块
import schemas
import models
import database
import crud
from core.security import get_current_user
from utils.response import success_response, error_response

router = APIRouter(prefix="/pets", tags=["宠物模块"])


@router.get("", response_model=schemas.ResponseModel)
async def get_pets_list(
    page: int = Query(1, ge=1),
    size: int = Query(20, le=50),
    species: Optional[str] = Query(None),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    获取宠物列表
    """
    pets, total = crud.get_user_pets(db, current_user.id, page, size)
    
    pet_list = []
    for pet in pets:
        pet_data = {
            "pet_id": pet.id,
            "name": pet.name,
            "species": pet.species,
            "breed": pet.breed,
            "age": pet.age,
            "gender": pet.gender,
            "weight": pet.weight,
            "avatar_url": pet.avatar_url,
            "created_at": pet.created_at.isoformat()
        }
        pet_list.append(pet_data)
    
    pagination_data = {
        "items": pet_list,
        "total": total,
        "page": page,
        "size": size,
        "pages": (total + size - 1) // size
    }
    
    return success_response(data=pagination_data, message="获取成功")


@router.post("", response_model=schemas.ResponseModel)
async def create_pet(
    pet_data: schemas.PetCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    创建宠物档案
    """
    pet = crud.create_pet(
        db,
        name=pet_data.name,
        species=pet_data.species,
        breed=pet_data.breed,
        age=pet_data.age,
        gender=pet_data.gender,
        weight=pet_data.weight,
        owner_id=current_user.id
    )
    
    pet_data = {
        "pet_id": pet.id,
        "name": pet.name,
        "species": pet.species,
        "breed": pet.breed,
        "age": pet.age,
        "gender": pet.gender,
        "weight": pet.weight,
        "avatar_url": pet.avatar_url,
        "created_at": pet.created_at.isoformat()
    }
    
    return success_response(data=pet_data, message="宠物档案创建成功")


@router.get("/{pet_id}", response_model=schemas.ResponseModel)
async def get_pet_detail(
    pet_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    获取宠物详细信息
    """
    pet = crud.get_pet(db, pet_id)
    if not pet or pet.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="宠物不存在或无权访问")
    
    pet_data = {
        "pet_id": pet.id,
        "name": pet.name,
        "species": pet.species,
        "breed": pet.breed,
        "age": pet.age,
        "gender": pet.gender,
        "weight": pet.weight,
        "avatar_url": pet.avatar_url,
        "created_at": pet.created_at.isoformat(),
        "updated_at": pet.updated_at.isoformat()
    }
    
    return success_response(data=pet_data, message="获取成功")


@router.put("/{pet_id}", response_model=schemas.ResponseModel)
async def update_pet(
    pet_id: int,
    pet_update: schemas.PetUpdate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    更新宠物信息
    """
    pet = crud.get_pet(db, pet_id)
    if not pet or pet.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="宠物不存在或无权修改")
    
    updated_pet = crud.update_pet(db, pet_id, pet_update)
    
    pet_data = {
        "pet_id": updated_pet.id,
        "name": updated_pet.name,
        "species": updated_pet.species,
        "breed": updated_pet.breed,
        "age": updated_pet.age,
        "gender": updated_pet.gender,
        "weight": updated_pet.weight,
        "avatar_url": updated_pet.avatar_url
    }
    
    return success_response(data=pet_data, message="宠物信息更新成功")


@router.delete("/{pet_id}", response_model=schemas.ResponseModel)
async def delete_pet(
    pet_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    删除宠物档案
    """
    pet = crud.get_pet(db, pet_id)
    if not pet or pet.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="宠物不存在或无权删除")
    
    crud.delete_pet(db, pet_id)
    
    return success_response(message="宠物档案删除成功")


@router.get("/{pet_id}/health-records", response_model=schemas.ResponseModel)
async def get_health_records(
    pet_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, le=50),
    record_type: Optional[str] = Query(None),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    获取宠物健康记录
    """
    pet = crud.get_pet(db, pet_id)
    if not pet or pet.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="宠物不存在或无权访问")
    
    records, total = crud.get_pet_health_records(db, pet_id, page, size, record_type)
    
    record_list = []
    for record in records:
        record_data = {
            "record_id": record.id,
            "record_type": record.record_type,
            "value": record.value,
            "notes": record.notes,
            "record_date": record.record_date.isoformat(),
            "created_at": record.created_at.isoformat()
        }
        record_list.append(record_data)
    
    pagination_data = {
        "items": record_list,
        "total": total,
        "page": page,
        "size": size,
        "pages": (total + size - 1) // size
    }
    
    return success_response(data=pagination_data, message="获取成功")


@router.post("/{pet_id}/health-records", response_model=schemas.ResponseModel)
async def create_health_record(
    pet_id: int,
    record_data: schemas.HealthRecordCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    添加宠物健康记录
    """
    pet = crud.get_pet(db, pet_id)
    if not pet or pet.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="宠物不存在或无权访问")
    
    record = crud.create_health_record(db, pet_id, record_data)
    
    record_data = {
        "record_id": record.id,
        "record_type": record.record_type,
        "value": record.value,
        "notes": record.notes,
        "record_date": record.record_date.isoformat(),
        "created_at": record.created_at.isoformat()
    }
    
    return success_response(data=record_data, message="健康记录添加成功")