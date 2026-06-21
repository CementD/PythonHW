from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from db.session import get_db
from models import Resource, UserRole
from schema import ResourceCreate, ResourceOut
from dependencies import RoleChecker

router = APIRouter(prefix="/resources", tags=["Resources"])


@router.get("/", response_model=list[ResourceOut])
def get_resources(
        resource_type: Optional[str] = Query(None),
        limit: int = Query(10, ge=1, le=100),
        offset: int = Query(0, ge=0),
        db: Session = Depends(get_db)
):
    query = db.query(Resource).filter(Resource.is_deleted == False)
    if resource_type:
        query = query.filter(Resource.resource_type == resource_type)

    return query.offset(offset).limit(limit).all()


@router.post("/", response_model=ResourceOut, status_code=status.HTTP_201_CREATED)
def create_resource(
        resource: ResourceCreate,
        db: Session = Depends(get_db),
        _=Depends(RoleChecker([UserRole.ADMIN, UserRole.MANAGER]))
):
    new_resource = Resource(**resource.model_dump())
    db.add(new_resource)
    db.commit()
    db.refresh(new_resource)
    return new_resource


@router.delete("/{resource_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resource(
        resource_id: int,
        db: Session = Depends(get_db),
        _=Depends(RoleChecker([UserRole.ADMIN]))
):
    resource = db.query(Resource).filter(Resource.id == resource_id).first()
    if not resource or resource.is_deleted:
        raise HTTPException(status_code=404, detail="Resource not found")

    resource.is_deleted = True
    db.commit()