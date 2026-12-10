import os
import uuid
from typing import List

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.domain import CATEGORY_ORDER, Service
from app.repositories.base_repo import ServiceRepository
from app.rules import detect_image_extension
from app.schemas.dtos import ServiceCreateRequest, ServiceUpdateRequest, ServiceResponse


class ServiceAdminService:
    """Gestión del catálogo de servicios por el administrador (FR-06)."""

    def __init__(self, db: Session):
        self.db = db
        self.repo = ServiceRepository(db)

    def list_all(self) -> List[ServiceResponse]:
        services = sorted(
            self.repo.list_all_ordered(),
            key=lambda s: (CATEGORY_ORDER.index(s.category), s.id),
        )
        return [ServiceResponse.model_validate(s) for s in services]

    def create(self, payload: ServiceCreateRequest) -> ServiceResponse:
        name = payload.name.strip()
        self._ensure_name_free(name)
        service = Service(
            name=name,
            description=payload.description,
            category=payload.category,
            price=payload.price,
            duration_minutes=payload.duration_minutes,
        )
        self._save(service)
        return ServiceResponse.model_validate(service)

    def update(self, service_id: int, payload: ServiceUpdateRequest) -> ServiceResponse:
        service = self._get_or_404(service_id)
        changes = payload.model_dump(exclude_unset=True)
        if "name" in changes:
            changes["name"] = changes["name"].strip()
            if changes["name"] != service.name:
                self._ensure_name_free(changes["name"])
        for field, value in changes.items():
            setattr(service, field, value)
        self._save(service)
        return ServiceResponse.model_validate(service)

    def set_image(self, service_id: int, data: bytes) -> ServiceResponse:
        service = self._get_or_404(service_id)
        if len(data) > settings.MAX_IMAGE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="La imagen supera el tamaño máximo de 2 MB",
            )
        extension = detect_image_extension(data)
        if extension is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Formato no válido. Usa JPG, PNG o WEBP",
            )
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        filename = f"{uuid.uuid4().hex}{extension}"
        with open(os.path.join(settings.UPLOAD_DIR, filename), "wb") as handle:
            handle.write(data)
        previous = service.image_url
        service.image_url = f"/uploads/{filename}"
        self._save(service)
        self._remove_file(previous)
        return ServiceResponse.model_validate(service)

    def _get_or_404(self, service_id: int) -> Service:
        service = self.repo.get_by_id(service_id)
        if not service:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Servicio no encontrado",
            )
        return service

    def _ensure_name_free(self, name: str) -> None:
        if self.repo.get_by_name(name):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ya existe un servicio con ese nombre",
            )

    def _save(self, service: Service) -> None:
        try:
            self.repo.save(service)
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ya existe un servicio con ese nombre",
            )

    @staticmethod
    def _remove_file(image_url) -> None:
        if not image_url or not image_url.startswith("/uploads/"):
            return
        path = os.path.join(settings.UPLOAD_DIR, os.path.basename(image_url))
        try:
            os.remove(path)
        except OSError:
            pass
