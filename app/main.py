from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import get_settings
from app.database import Base, SessionLocal, engine
from app.models import User, UserRole
from app.routers import auth, departments, employees
from app.security import hash_password


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    settings = get_settings()
    with SessionLocal() as db:
        if db.query(User).filter(User.role == UserRole.ADMIN).first() is None:
            db.add(
                User(
                    email=settings.initial_admin_email.lower(),
                    hashed_password=hash_password(settings.initial_admin_password),
                    role=UserRole.ADMIN,
                )
            )
            db.commit()
    yield


app = FastAPI(
    title="Employee Management API",
    description="Backend API for employee records, departments, authentication, and role-based access.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(auth.router, prefix="/api/v1")
app.include_router(employees.router, prefix="/api/v1")
app.include_router(departments.router, prefix="/api/v1")


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
