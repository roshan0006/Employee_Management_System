from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.dependencies import DbSession, get_current_user, require_roles
from app.models import Department, Employee, User, UserRole
from app.schemas import DepartmentCreate, DepartmentRead, DepartmentUpdate

router = APIRouter(prefix="/departments", tags=["departments"])
MANAGERS = (UserRole.ADMIN, UserRole.HR)


@router.get("", response_model=list[DepartmentRead])
def list_departments(
    db: DbSession, _: Annotated[User, Depends(get_current_user)]
) -> list[Department]:
    return list(db.scalars(select(Department).order_by(Department.name)).all())


@router.post("", response_model=DepartmentRead, status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreate,
    db: DbSession,
    _: Annotated[User, Depends(require_roles(*MANAGERS))],
) -> Department:
    department = Department(**payload.model_dump())
    db.add(department)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Department name already exists") from None
    db.refresh(department)
    return department


@router.patch("/{department_id}", response_model=DepartmentRead)
def update_department(
    department_id: int,
    payload: DepartmentUpdate,
    db: DbSession,
    _: Annotated[User, Depends(require_roles(*MANAGERS))],
) -> Department:
    department = db.get(Department, department_id)
    if department is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(department, field, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Department name already exists") from None
    db.refresh(department)
    return department


@router.delete("/{department_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_department(
    department_id: int,
    db: DbSession,
    _: Annotated[User, Depends(require_roles(*MANAGERS))],
) -> None:
    department = db.get(Department, department_id)
    if department is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
    if db.scalar(select(Employee.id).where(Employee.department_id == department_id).limit(1)) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Reassign employees before deleting this department",
        )
    db.delete(department)
    db.commit()
