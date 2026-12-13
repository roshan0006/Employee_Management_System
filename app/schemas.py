from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, model_validator

from app.models import UserRole

NonEmpty = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Password = Annotated[str, StringConstraints(min_length=8, max_length=128)]


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserRead(BaseModel):
    id: int
    email: EmailStr
    role: UserRole
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class EmployeeCreate(BaseModel):
    employee_code: NonEmpty
    first_name: NonEmpty
    last_name: NonEmpty
    email: EmailStr
    password: Password
    job_title: NonEmpty
    hire_date: date
    salary: Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
    department_id: int | None = None
    role: Literal[UserRole.HR, UserRole.EMPLOYEE] = UserRole.EMPLOYEE


class EmployeeUpdate(BaseModel):
    employee_code: NonEmpty | None = None
    first_name: NonEmpty | None = None
    last_name: NonEmpty | None = None
    email: EmailStr | None = None
    job_title: NonEmpty | None = None
    hire_date: date | None = None
    salary: Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)] | None = None
    department_id: int | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def reject_null_required_fields(self):
        nullable_fields = {"department_id"}
        for field in self.model_fields_set - nullable_fields:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class EmployeeRead(BaseModel):
    id: int
    employee_code: str
    first_name: str
    last_name: str
    email: EmailStr
    job_title: str
    hire_date: date
    salary: Decimal
    is_active: bool
    department_id: int | None
    user_id: int

    model_config = ConfigDict(from_attributes=True)


class DepartmentCreate(BaseModel):
    name: NonEmpty
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None


class DepartmentUpdate(BaseModel):
    name: NonEmpty | None = None
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None

    @model_validator(mode="after")
    def reject_null_name(self):
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("name cannot be null")
        return self


class DepartmentRead(BaseModel):
    id: int
    name: str
    description: str | None

    model_config = ConfigDict(from_attributes=True)
