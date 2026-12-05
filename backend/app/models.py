from datetime import datetime, timezone
from typing import Optional
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Machine(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    initial_cost: float = Field(ge=0)
    avg_power_watts: float = Field(default=120.0, ge=0)
    kwh_price: float = Field(default=0.18, ge=0)
    purchase_date: datetime = Field(default_factory=utc_now)


class FilamentSpool(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    brand: str
    material: str
    color: str
    initial_weight_g: float = Field(gt=0)
    remaining_weight_g: float = Field(ge=0)
    purchase_price: float = Field(ge=0)
    created_at: datetime = Field(default_factory=utc_now)

    @property
    def cost_per_gram(self) -> float:
        return self.purchase_price / self.initial_weight_g


class ConsumableItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    unit_cost: float = Field(ge=0)
    quantity_in_stock: int = Field(default=0, ge=0)


class PrintJob(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    category: str = "general"
    status: str = "completed"  # completed, failed, sold
    machine_id: Optional[int] = Field(default=None, foreign_key="machine.id")
    spool_id: Optional[int] = Field(default=None, foreign_key="filamentspool.id")
    grams_used: float = Field(ge=0)  # Inclui modelo + purga + torre + suportes
    duration_minutes: float = Field(ge=0)
    consumable_id: Optional[int] = Field(default=None, foreign_key="consumableitem.id")
    consumable_qty: int = Field(default=0, ge=0)
    production_cost: float = Field(ge=0)
    created_at: datetime = Field(default_factory=utc_now)


class Sale(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    print_job_id: int = Field(foreign_key="printjob.id")
    channel: str = "direct"
    sale_price: float = Field(ge=0)
    fees_and_shipping: float = Field(default=0.0, ge=0)
    net_profit: float
    sold_at: datetime = Field(default_factory=utc_now)


class Invoice(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    supplier: str
    filename: Optional[str] = None
    status: str = "draft"  # draft, confirmed
    total_amount: float = Field(default=0.0, ge=0)
    created_at: datetime = Field(default_factory=utc_now)


class InvoiceLine(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    invoice_id: int = Field(foreign_key="invoice.id")
    description: str
    item_type: str = "spool"  # spool, consumable, other
    weight_grams: Optional[float] = None
    quantity: int = Field(default=1, ge=1)
    line_total: float = Field(ge=0)
    brand: str = "Generic"
    material: str = "PLA"
    color: str = "Black"
    
class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True)
    password_hash: str
    role: str = Field(default="client")  # "admin" ou "client"
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=utc_now)