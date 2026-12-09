from typing import List
from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import require_roles
from app.models.domain import User, UserRole
from app.schemas.dtos import ServiceCreateRequest, ServiceUpdateRequest, ServiceResponse
from app.services.service_admin import ServiceAdminService

router = APIRouter(
    prefix="/admin/servicios", tags=["Administración del Catálogo (FR-06)"]
)


@router.get("", response_model=List[ServiceResponse])
def list_all_services(
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
    db: Session = Depends(get_db),
):
    return ServiceAdminService(db).list_all()


@router.post("", response_model=ServiceResponse, status_code=status.HTTP_201_CREATED)
def create_service(
    payload: ServiceCreateRequest,
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
    db: Session = Depends(get_db),
):
    return ServiceAdminService(db).create(payload)


@router.patch("/{service_id}", response_model=ServiceResponse)
def update_service(
    service_id: int,
    payload: ServiceUpdateRequest,
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
    db: Session = Depends(get_db),
):
    return ServiceAdminService(db).update(service_id, payload)


@router.post("/{service_id}/imagen", response_model=ServiceResponse)
def upload_service_image(
    service_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles([UserRole.ADMIN])),
    db: Session = Depends(get_db),
):
    data = file.file.read(settings.MAX_IMAGE_BYTES + 1)
    return ServiceAdminService(db).set_image(service_id, data)
