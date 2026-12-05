from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.auth import require_admin
from app.database import get_session
from app.models import ConsumableItem, FilamentSpool, Invoice, InvoiceLine, User
from app.schemas import InvoiceLineRead, InvoiceParseTextRequest, InvoiceRead
from app.services.invoice_parser import parse_invoice_lines

router = APIRouter(prefix="/invoices", tags=["Invoices"])


def _to_invoice_read(invoice: Invoice, session: Session) -> InvoiceRead:
    lines = session.exec(
        select(InvoiceLine).where(InvoiceLine.invoice_id == invoice.id)
    ).all()
    return InvoiceRead(
        id=invoice.id,
        supplier=invoice.supplier,
        filename=invoice.filename,
        status=invoice.status,
        total_amount=invoice.total_amount,
        created_at=invoice.created_at,
        lines=[
            InvoiceLineRead(
                id=line.id,
                invoice_id=line.invoice_id,
                description=line.description,
                item_type=line.item_type,
                weight_grams=line.weight_grams,
                quantity=line.quantity,
                line_total=line.line_total,
                brand=line.brand,
                material=line.material,
                color=line.color,
            )
            for line in lines
        ],
    )


@router.post("/parse-text", response_model=InvoiceRead, status_code=201)
def parse_invoice_text(
    payload: InvoiceParseTextRequest,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    parsed_lines = parse_invoice_lines(payload.raw_text)
    if not parsed_lines:
        raise HTTPException(
            status_code=400,
            detail="Could not extract any valid items from the provided text",
        )

    total_amount = round(sum(item.line_total for item in parsed_lines), 2)

    invoice = Invoice(
        supplier=payload.supplier,
        filename=payload.filename,
        status="draft",
        total_amount=total_amount,
    )
    session.add(invoice)
    session.flush()

    for item in parsed_lines:
        line = InvoiceLine(
            invoice_id=invoice.id,
            description=item.description,
            item_type=item.item_type,
            weight_grams=item.weight_grams,
            quantity=item.quantity,
            line_total=item.line_total,
            brand=item.brand,
            material=item.material,
            color=item.color,
        )
        session.add(line)

    session.commit()
    session.refresh(invoice)
    return _to_invoice_read(invoice, session)


@router.get("", response_model=list[InvoiceRead])
def list_invoices(
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    invoices = session.exec(select(Invoice)).all()
    return [_to_invoice_read(inv, session) for inv in invoices]


@router.get("/{invoice_id}", response_model=InvoiceRead)
def get_invoice(
    invoice_id: int,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    invoice = session.get(Invoice, invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return _to_invoice_read(invoice, session)


@router.post("/{invoice_id}/confirm", response_model=InvoiceRead)
def confirm_invoice(
    invoice_id: int,
    session: Session = Depends(get_session),
    _: User = Depends(require_admin),
):
    invoice = session.get(Invoice, invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if invoice.status == "confirmed":
        raise HTTPException(status_code=400, detail="Invoice is already confirmed")

    lines = session.exec(
        select(InvoiceLine).where(InvoiceLine.invoice_id == invoice.id)
    ).all()

    for line in lines:
        if line.item_type == "spool":
            weight = line.weight_grams if (line.weight_grams and line.weight_grams > 0) else 1000.0
            qty = max(1, line.quantity)
            per_spool_weight = round(weight / qty, 2) if qty > 1 and line.weight_grams else weight
            per_spool_price = round(line.line_total / qty, 4) if qty > 1 else line.line_total

            for _ in range(qty):
                spool = FilamentSpool(
                    brand=line.brand,
                    material=line.material,
                    color=line.color,
                    initial_weight_g=per_spool_weight,
                    remaining_weight_g=per_spool_weight,
                    purchase_price=per_spool_price,
                )
                session.add(spool)

        elif line.item_type == "consumable":
            existing = session.exec(
                select(ConsumableItem).where(ConsumableItem.name == line.description)
            ).first()
            unit_cost = round(line.line_total / max(1, line.quantity), 4)

            if existing:
                existing.quantity_in_stock += line.quantity
                if unit_cost > 0:
                    existing.unit_cost = unit_cost
                session.add(existing)
            else:
                new_item = ConsumableItem(
                    name=line.description,
                    unit_cost=unit_cost,
                    quantity_in_stock=line.quantity,
                )
                session.add(new_item)

    invoice.status = "confirmed"
    session.add(invoice)
    session.commit()
    session.refresh(invoice)
    return _to_invoice_read(invoice, session)