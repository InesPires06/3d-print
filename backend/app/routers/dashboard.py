from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app.auth import require_admin
from app.database import get_session
from app.models import Machine, PrintJob, Sale, User
from app.services.costing import BreakEvenSummary, calculate_break_even

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

@router.get("/break-even", response_model=BreakEvenSummary)
def get_break_even(
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    machines = session.exec(select(Machine)).all()
    jobs = session.exec(select(PrintJob)).all()
    sales = session.exec(select(Sale)).all()

    total_machine_investment = sum(m.initial_cost for m in machines)
    total_production_costs = sum(j.production_cost for j in jobs)
    total_revenue = sum(s.sale_price for s in sales)
    total_fees = sum(s.fees_and_shipping for s in sales)

    return calculate_break_even(
        total_machine_investment=total_machine_investment,
        total_production_costs=total_production_costs,
        total_revenue=total_revenue,
        total_fees=total_fees,
    )