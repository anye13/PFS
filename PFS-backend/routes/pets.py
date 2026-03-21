from fastapi import APIRouter, Depends, HTTPException, Query, File, UploadFile, Form, Request
from fastapi.params import Path as FastAPIPath
from sqlalchemy.orm import Session
from typing import List, Optional
import os
import shutil
from pathlib import Path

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
    name: str = Form(...),
    species: str = Form(...),
    breed: Optional[str] = Form(None),
    age: Optional[int] = Form(None),
    gender: Optional[str] = Form(None),
    weight: Optional[float] = Form(None),
    birthday: Optional[str] = Form(None),
    is_neutered: bool = Form(False),
    avatar: Optional[UploadFile] = File(None),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    创建宠物档案，支持上传头像图片
    """
    print(f"\n=== 开始创建宠物 ===")
    print(f"用户 ID: {current_user.id}")
    print(f"宠物名字：{name}")
    print(f"物种：{species}")
    print(f"品种：{breed}")
    print(f"年龄：{age}")
    print(f"性别：{gender}")
    print(f"体重：{weight}")
    print(f"生日：{birthday}")
    print(f"是否绝育：{is_neutered}")
    print(f"是否有上传图片：{'是' if avatar else '否'}")
    
    # 处理上传的图片
    avatar_url = None
    if avatar:
        try:
            print(f"\n开始处理图片上传...")
            print(f"文件名：{avatar.filename}")
            print(f"文件类型：{avatar.content_type}")
            
            # 确保上传目录存在 (在 static 目录下)
            upload_dir = Path("static/pets")
            upload_dir.mkdir(parents=True, exist_ok=True)
            print(f"上传目录：{upload_dir.absolute()}")
            
            # 生成安全的文件名
            file_extension = avatar.filename.split(".")[-1] if "." in avatar.filename else "jpg"
            import uuid
            safe_filename = f"{uuid.uuid4()}.{file_extension}"
            file_path = upload_dir / safe_filename
            print(f"保存路径：{file_path}")
            
            # 保存文件
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(avatar.file, buffer)
            print(f"文件保存成功!")
            
            # 生成访问 URL
            avatar_url = f"/static/pets/{safe_filename}"
            print(f"访问 URL: {avatar_url}")
        except Exception as e:
            print(f"❌ 图片上传失败：{str(e)}")
            import traceback
            traceback.print_exc()
            raise HTTPException(status_code=500, detail=f"图片上传失败：{str(e)}")
    
    # 处理空字符串为 None
    if breed == "":
        breed = None
    if gender == "":
        gender = None
    if birthday == "":
        birthday = None
    
    # 解析生日
    from datetime import datetime
    birthday_date = None
    if birthday:
        try:
            birthday_date = datetime.strptime(birthday, '%Y-%m-%d').date()
        except:
            pass
    
    try:
        print(f"\n开始创建数据库记录...")
        # 创建宠物记录
        pet = crud.create_pet(
            db,
            name=name,
            species=species,
            breed=breed,
            age=age,
            gender=gender,
            weight=weight,
            owner_id=current_user.id,
            avatar_url=avatar_url,
            birthday=birthday_date,
            is_neutered=is_neutered
        )
        print(f"✅ 宠物创建成功！ID: {pet.id}")
    except Exception as e:
        print(f"❌ 数据库操作失败：{str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"创建宠物失败：{str(e)}")
    
    pet_data = {
        "pet_id": pet.id,
        "name": pet.name,
        "species": pet.species,
        "breed": pet.breed,
        "age": pet.age,
        "gender": pet.gender,
        "weight": pet.weight,
        "birthday": pet.birthday.isoformat() if pet.birthday else None,
        "is_neutered": pet.is_neutered,
        "avatar_url": pet.avatar_url,
        "created_at": pet.created_at.isoformat()
    }
    
    print(f"=== 宠物创建完成 ===\n")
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
        "birthday": pet.birthday.isoformat() if pet.birthday else None,
        "is_neutered": pet.is_neutered,
        "avatar_url": pet.avatar_url,
        "created_at": pet.created_at.isoformat(),
        "updated_at": pet.updated_at.isoformat()
    }
    
    return success_response(data=pet_data, message="获取成功")


@router.put("/{pet_id}")
async def update_pet(
    request: Request,
    pet_id: int = FastAPIPath(..., gt=0),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    更新宠物信息，支持上传新头像
    """
    print(f"\n=== 开始更新宠物信息 ===")
    print(f"用户 ID: {current_user.id}")
    print(f"宠物 ID: {pet_id}")
    
    try:
        # 直接解析 multipart 表单
        form = await request.form()
        
        name = form.get('name')
        species = form.get('species')
        breed = form.get('breed')
        age = form.get('age')
        gender = form.get('gender')
        weight = form.get('weight')
        avatar = form.get('avatar')
        
        print(f"接收到的数据:")
        print(f"  name: {name}")
        print(f"  species: {species}")
        print(f"  breed: {breed}")
        print(f"  age: {age}")
        print(f"  gender: {gender}")
        print(f"  weight: {weight}")
        print(f"  avatar: {avatar.filename if hasattr(avatar, 'filename') else 'None'}")
        
        pet = crud.get_pet(db, pet_id)
        if not pet or pet.owner_id != current_user.id:
            raise HTTPException(status_code=404, detail="宠物不存在或无权修改")
        
        # 处理上传的图片
        avatar_url = pet.avatar_url  # 默认使用原有头像
        if avatar and hasattr(avatar, 'filename') and avatar.filename:
            try:
                print(f"\n开始处理新图片上传...")
                print(f"文件名：{avatar.filename}")
                print(f"文件类型：{avatar.content_type}")
                print(f"文件大小：{getattr(avatar, 'size', 'unknown')}")
                
                # 确保上传目录存在
                upload_dir = Path("static/pets")
                upload_dir.mkdir(parents=True, exist_ok=True)
                print(f"上传目录：{upload_dir.absolute()}")
                
                # 生成安全的文件名
                import uuid
                file_extension = avatar.filename.split(".")[-1] if "." in avatar.filename else "jpg"
                safe_filename = f"{uuid.uuid4()}.{file_extension}"
                file_path = upload_dir / safe_filename
                print(f"保存路径：{file_path}")
                
                # 读取文件内容并保存
                print(f"开始读取文件内容...")
                contents = await avatar.read()
                print(f"已读取 {len(contents)} 字节")
                
                print(f"开始保存文件...")
                with open(file_path, "wb") as buffer:
                    buffer.write(contents)
                print(f"✅ 文件保存成功!")
                
                # 生成访问 URL
                avatar_url = f"/static/pets/{safe_filename}"
                print(f"新头像 URL: {avatar_url}")
            except Exception as e:
                print(f"❌ 图片上传失败：{str(e)}")
                import traceback
                traceback.print_exc()
                raise HTTPException(status_code=500, detail=f"图片上传失败：{str(e)}")
        
        # 构建更新数据 - 过滤空字符串和无效值
        update_data = {}
        
        # 处理 name
        if name is not None:
            name_str = str(name).strip()
            if name_str:
                update_data["name"] = name_str
        
        # 处理 species
        if species is not None:
            species_str = str(species).strip()
            if species_str:
                update_data["species"] = species_str
        
        # 处理 breed
        if breed is not None:
            breed_str = str(breed).strip()
            if breed_str:
                update_data["breed"] = breed_str
        
        # 处理 age
        if age is not None and str(age).strip():
            try:
                update_data["age"] = int(str(age).strip())
            except (ValueError, TypeError):
                print(f"⚠️ 年龄格式不正确：{age}")
        
        # 处理 gender
        if gender is not None:
            gender_str = str(gender).strip()
            if gender_str:
                update_data["gender"] = gender_str
        
        # 处理 weight
        if weight is not None and str(weight).strip():
            try:
                update_data["weight"] = float(str(weight).strip())
            except (ValueError, TypeError):
                print(f"⚠️ 体重格式不正确：{weight}")
        
        if avatar_url:
            update_data["avatar_url"] = avatar_url
        
        print(f"\n更新数据：{update_data}")
        
        # 使用 Pydantic 模型进行验证
        from schemas.pet import PetUpdate
        pet_update = PetUpdate(**update_data)
        
        updated_pet = crud.update_pet(db, pet_id, pet_update)
        
        print(f"✅ 宠物信息更新成功！")
        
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
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 更新宠物失败：{str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"更新宠物失败：{str(e)}")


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


@router.get("/{pet_id}/photos", response_model=schemas.ResponseModel)
async def get_pet_photos(
    pet_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    获取宠物相册
    """
    pet = crud.get_pet(db, pet_id)
    if not pet or pet.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="宠物不存在或无权访问")
    
    photos = crud.get_pet_photos(db, pet_id)
    
    photo_list = []
    for photo in photos:
        photo_data = {
            "id": photo.id,
            "photo_url": photo.photo_url,
            "description": photo.description,
            "is_primary": photo.is_primary,
            "created_at": photo.created_at.isoformat()
        }
        photo_list.append(photo_data)
    
    return success_response(data={"items": photo_list}, message="获取成功")


@router.post("/{pet_id}/photos", response_model=schemas.ResponseModel)
async def upload_pet_photo(
    pet_id: int,
    photo: UploadFile = File(...),
    description: Optional[str] = Form(None),
    is_primary: bool = Form(False),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    上传宠物照片
    """
    pet = crud.get_pet(db, pet_id)
    if not pet or pet.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="宠物不存在或无权访问")
    
    # 处理图片上传
    try:
        upload_dir = Path("static/pets")
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        import uuid
        file_extension = photo.filename.split(".")[-1] if "." in photo.filename else "jpg"
        safe_filename = f"{uuid.uuid4()}.{file_extension}"
        file_path = upload_dir / safe_filename
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(photo.file, buffer)
        
        photo_url = f"/static/pets/{safe_filename}"
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"图片上传失败：{str(e)}")
    
    # 创建数据库记录
    new_photo = crud.create_pet_photo(db, pet_id, photo_url, description, is_primary)
    
    photo_data = {
        "id": new_photo.id,
        "photo_url": new_photo.photo_url,
        "description": new_photo.description,
        "is_primary": new_photo.is_primary,
        "created_at": new_photo.created_at.isoformat()
    }
    
    return success_response(data=photo_data, message="照片上传成功")


@router.delete("/{pet_id}/photos/{photo_id}", response_model=schemas.ResponseModel)
async def delete_pet_photo(
    pet_id: int,
    photo_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    删除宠物照片
    """
    pet = crud.get_pet(db, pet_id)
    if not pet or pet.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="宠物不存在或无权访问")
    
    success = crud.delete_pet_photo(db, photo_id)
    
    if success:
        return success_response(message="照片删除成功")
    else:
        raise HTTPException(status_code=404, detail="照片不存在")