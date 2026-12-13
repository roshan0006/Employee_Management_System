from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from app.dependencies import DbSession, get_current_user, require_roles
from app.models import Department, Employee, User, UserRole
from app.schemas import EmployeeCreate, EmployeeRead, EmployeeUpdate
from app.security import hash_password

router = APIRouter(prefix="/employees", tags=["employees"])
MANAGERS = (UserRole.ADMIN, UserRole.HR)


def _get_employee(db: DbSession, employee_id: int) -> Employee:
    employee = db.scalar(
        select(Employee)
        .options(selectinload(Employee.user))
        .where(Employee.id == employee_id)
    )
    if employee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    return employee


@router.post("", response_model=EmployeeRead, status_code=status.HTTP_201_CREATED)
def create_employee(
    payload: EmployeeCreate,
    db: DbSession,
    _: Annotated[User, Depends(require_roles(*MANAGERS))],
) -> Employee:
    if payload.department_id is not None and db.get(Department, payload.department_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")

    employee_data = payload.model_dump(exclude={"password", "role"})
    employee_data["email"] = payload.email.lower()
    user = User(
        email=payload.email.lower(),
        hashed_password=hash_password(payload.password),
        role=payload.role,
    )
    employee = Employee(**employee_data, user=user)
    db.add(employee)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Employee code or email is already in use",
        ) from None
    db.refresh(employee)
    return employee


@router.get("", response_model=list[EmployeeRead])
def list_employees(
    db: DbSession,
    _: Annotated[User, Depends(require_roles(*MANAGERS))],
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    department_id: int | None = None,
    active: bool | None = None,
) -> list[Employee]:
    statement = select(Employee).order_by(Employee.id).offset(offset).limit(limit)
    if department_id is not None:
        statement = statement.where(Employee.department_id == department_id)
    if active is not None:
        statement = statement.where(Employee.is_active.is_(active))
    return list(db.scalars(statement).all())


@router.get("/me", response_model=EmployeeRead)
def read_my_employee_profile(
    db: DbSession, user: Annotated[User, Depends(get_current_user)]
) -> Employee:
    employee = db.scalar(select(Employee).where(Employee.user_id == user.id))
    if employee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee profile not found")
    return employee


@router.get("/{employee_id}", response_model=EmployeeRead)
def read_employee(
    employee_id: int,
    db: DbSession,
    user: Annotated[User, Depends(get_current_user)],
) -> Employee:
    employee = _get_employee(db, employee_id)
    if user.role not in MANAGERS and employee.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
    return employee


@router.patch("/{employee_id}", response_model=EmployeeRead)
def update_employee(
    employee_id: int,
    payload: EmployeeUpdate,
    db: DbSession,
    _: Annotated[User, Depends(require_roles(*MANAGERS))],
) -> Employee:
    employee = _get_employee(db, employee_id)
    changes = payload.model_dump(exclude_unset=True)
    if "department_id" in changes and changes["department_id"] is not None:
        if db.get(Department, changes["department_id"]) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
    for field, value in changes.items():
        setattr(employee, field, value)
    if "email" in changes:
        employee.email = changes["email"].lower()
        employee.user.email = employee.email
    if "is_active" in changes:
        employee.user.is_active = employee.is_active
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Employee code or email is already in use",
        ) from None
    db.refresh(employee)
    return employee


@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_employee(
    employee_id: int,
    db: DbSession,
    _: Annotated[User, Depends(require_roles(*MANAGERS))],
) -> None:
    employee = _get_employee(db, employee_id)
    employee.is_active = False
    employee.user.is_active = False
    db.commit()
