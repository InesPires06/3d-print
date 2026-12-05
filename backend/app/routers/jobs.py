from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.auth import require_admin
from app.database import get_session
from app.models import ConsumableItem, FilamentSpool, Machine, PrintJob, Sale, User
from app.schemas import PrintJobCreate, PrintJobRead, SaleCreate, SaleRead
from app.services.costing import calculate_net_profit, calculate_production_cost

router = APIRouter(prefix="/operations", tags=["Operations"])


@router.post("/jobs", response_model=PrintJobRead, status_code=201)
def create_print_job(
    payload: PrintJobCreate,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    cost_per_gram = 0.0
    spool: FilamentSpool | None = None
    if payload.spool_id is not None:
        spool = session.get(FilamentSpool, payload.spool_id)
        if not spool:
            raise HTTPException(status_code=404, detail="Filament spool not found")
        if payload.grams_used > spool.remaining_weight_g:
            raise HTTPException(
                status_code=400,
                detail="Not enough filament remaining on spool",
            )
        cost_per_gram = spool.cost_per_gram

    avg_power_watts = 120.0
    kwh_price = 0.18
    if payload.machine_id is not None:
        machine = session.get(Machine, payload.machine_id)
        if not machine:
            raise HTTPException(status_code=404, detail="Machine not found")
        avg_power_watts = machine.avg_power_watts
        kwh_price = machine.kwh_price

    consumable_unit_cost = 0.0
    consumable: ConsumableItem | None = None
    if payload.consumable_qty > 0:
        if payload.consumable_id is None:
            raise HTTPException(
                status_code=400,
                detail="consumable_id is required when consumable_qty > 0",
            )
        consumable = session.get(ConsumableItem, payload.consumable_id)
        if not consumable:
            raise HTTPException(status_code=404, detail="Consumable item not found")
        if payload.consumable_qty > consumable.quantity_in_stock:
            raise HTTPException(
                status_code=400,
                detail="Not enough consumable stock",
            )
        consumable_unit_cost = consumable.unit_cost

    breakdown = calculate_production_cost(
        grams_used=payload.grams_used,
        cost_per_gram=cost_per_gram,
        duration_minutes=payload.duration_minutes,
        avg_power_watts=avg_power_watts,
        kwh_price=kwh_price,
        consumable_qty=payload.consumable_qty,
        consumable_unit_cost=consumable_unit_cost,
    )

    if spool is not None:
        spool.remaining_weight_g = round(spool.remaining_weight_g - payload.grams_used, 2)
        session.add(spool)

    if consumable is not None and payload.consumable_qty > 0:
        consumable.quantity_in_stock -= payload.consumable_qty
        session.add(consumable)

    job = PrintJob(
        title=payload.title,
        category=payload.category,
        status=payload.status,
        machine_id=payload.machine_id,
        spool_id=payload.spool_id,
        grams_used=payload.grams_used,
        duration_minutes=payload.duration_minutes,
        consumable_id=payload.consumable_id,
        consumable_qty=payload.consumable_qty,
        production_cost=breakdown.total_production_cost,
    )
    session.add(job)
    session.commit()
    session.refresh(job)
    return job


@router.get("/jobs", response_model=list[PrintJobRead])
def list_print_jobs(
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    return session.exec(select(PrintJob)).all()


@router.post("/sales", response_model=SaleRead, status_code=201)
def create_sale(
    payload: SaleCreate,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    job = session.get(PrintJob, payload.print_job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Print job not found")

    net_profit = calculate_net_profit(
        sale_price=payload.sale_price,
        production_cost=job.production_cost,
        fees_and_shipping=payload.fees_and_shipping,
    )
    job.status = "sold"

    sale = Sale(
        print_job_id=job.id,
        channel=payload.channel,
        sale_price=payload.sale_price,
        fees_and_shipping=payload.fees_and_shipping,
        net_profit=net_profit,
    )
    session.add(job)
    session.add(sale)
    session.commit()
    session.refresh(sale)

    return SaleRead(
        id=sale.id,
        print_job_id=sale.print_job_id,
        channel=sale.channel,
        sale_price=sale.sale_price,
        fees_and_shipping=sale.fees_and_shipping,
        production_cost=job.production_cost,
        net_profit=sale.net_profit,
        sold_at=sale.sold_at,
    )


@router.get("/sales", response_model=list[SaleRead])
def list_sales(
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    sales = session.exec(select(Sale)).all()
    result: list[SaleRead] = []
    for s in sales:
        job = session.get(PrintJob, s.print_job_id)
        prod_cost = job.production_cost if job else 0.0
        result.append(
            SaleRead(
                id=s.id,
                print_job_id=s.print_job_id,
                channel=s.channel,
                sale_price=s.sale_price,
                fees_and_shipping=s.fees_and_shipping,
                production_cost=prod_cost,
                net_profit=s.net_profit,
                sold_at=s.sold_at,
            )
        )
    return result