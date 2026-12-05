from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app.auth import get_current_user
from app.database import get_session
from app.models import FilamentSpool, PrintJob, User
from app.schemas import ClientCatalogItem

router = APIRouter(prefix="/client", tags=["Client Portal"])


@router.get("/catalog", response_model=list[ClientCatalogItem])
def get_client_catalog(
    session: Session = Depends(get_session),
    _: User = Depends(get_current_user),
):
    """Vista segura para utilizadores autenticados (admin ou client) sem dados financeiros."""
    jobs = session.exec(select(PrintJob)).all()
    items: list[ClientCatalogItem] = []

    for job in jobs:
        material: str | None = None
        color: str | None = None
        if job.spool_id is not None:
            spool = session.get(FilamentSpool, job.spool_id)
            if spool:
                material = spool.material
                color = spool.color

        items.append(
            ClientCatalogItem(
                id=job.id,
                title=job.title,
                category=job.category,
                status=job.status,
                material=material,
                color=color,
            )
        )

    return items