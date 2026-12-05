from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


from sqlmodel import Session, select
from app.database import engine, init_db
from app.models import User
from app.routers import auth_router, client, dashboard, inventory, invoices, jobs
from app.services.auth_service import hash_password


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    ensure_default_admin()
    yield

def ensure_default_admin() -> None:
    with Session(engine) as session:
        existing_admin = session.exec(select(User).where(User.role == "admin")).first()
        if existing_admin is None:
            admin_user = User(
                username="admin",
                password_hash=hash_password("admin123"),
                role="admin",
            )
            session.add(admin_user)
            session.commit()
            

app = FastAPI(
    title="PrintForge API",
    version="0.1.0",
    description="Backend API for 3D printing production, inventory, invoicing, and break-even tracking.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    return {"status": "ok"}



app.include_router(auth_router.router)
app.include_router(client.router)
app.include_router(dashboard.router)
app.include_router(inventory.router)
app.include_router(invoices.router)
app.include_router(jobs.router)