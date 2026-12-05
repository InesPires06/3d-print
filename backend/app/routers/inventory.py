from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.auth import require_admin
from app.database import get_session
from app.models import ConsumableItem, FilamentSpool, Machine, User
from app.schemas import (
    ConsumableCreate,
    ConsumableRead,
    MachineCreate,
    MachineRead,
    SpoolCreate,
    SpoolRead,
)

router = APIRouter(prefix="/inventory", tags=["Inventory"])


def _spool_to_read(spool: FilamentSpool) -> SpoolRead:
    return SpoolRead(
        id=spool.id,
        brand=spool.brand,
        material=spool.material,
        color=spool.color,
        initial_weight_g=spool.initial_weight_g,
        remaining_weight_g=spool.remaining_weight_g,
        purchase_price=spool.purchase_price,
        cost_per_gram=round(spool.cost_per_gram, 6),
        created_at=spool.created_at,
    )


@router.post("/machines", response_model=MachineRead, status_code=201)
def create_machine(
    payload: MachineCreate,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    machine = Machine(**payload.model_dump())
    session.add(machine)
    session.commit()
    session.refresh(machine)
    return machine


@router.get("/machines", response_model=list[MachineRead])
def list_machines(
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    return session.exec(select(Machine)).all()


@router.post("/spools", response_model=SpoolRead, status_code=201)
def create_spool(
    payload: SpoolCreate,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    remaining = (
        payload.remaining_weight_g
        if payload.remaining_weight_g is not None
        else payload.initial_weight_g
    )
    spool = FilamentSpool(
        brand=payload.brand,
        material=payload.material,
        color=payload.color,
        initial_weight_g=payload.initial_weight_g,
        remaining_weight_g=remaining,
        purchase_price=payload.purchase_price,
    )
    session.add(spool)
    session.commit()
    session.refresh(spool)
    return _spool_to_read(spool)


@router.get("/spools", response_model=list[SpoolRead])
def list_spools(
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    spools = session.exec(select(FilamentSpool)).all()
    return [_spool_to_read(s) for s in spools]


@router.post("/consumables", response_model=ConsumableRead, status_code=201)
def create_consumable(
    payload: ConsumableCreate,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    item = ConsumableItem(**payload.model_dump())
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


@router.get("/consumables", response_model=list[ConsumableRead])
def list_consumables(
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    return session.exec(select(ConsumableItem)).all()


@router.get("/spools/{spool_id}", response_model=SpoolRead)
def get_spool(
    spool_id: int,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    spool = session.get(FilamentSpool, spool_id)
    if not spool:
        raise HTTPException(status_code=404, detail="Spool not found")
    return _spool_to_read(spool)