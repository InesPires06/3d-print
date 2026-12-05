from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# --- Machine ---
class MachineCreate(BaseModel):
    name: str = Field(min_length=1)
    initial_cost: float = Field(ge=0)
    avg_power_watts: float = Field(default=120.0, ge=0)
    kwh_price: float = Field(default=0.18, ge=0)


class MachineRead(BaseModel):
    id: int
    name: str
    initial_cost: float
    avg_power_watts: float
    kwh_price: float
    purchase_date: datetime


# --- FilamentSpool ---
class SpoolCreate(BaseModel):
    brand: str = Field(min_length=1)
    material: str = Field(min_length=1)
    color: str = Field(min_length=1)
    initial_weight_g: float = Field(gt=0)
    remaining_weight_g: Optional[float] = Field(default=None, ge=0)
    purchase_price: float = Field(ge=0)


class SpoolRead(BaseModel):
    id: int
    brand: str
    material: str
    color: str
    initial_weight_g: float
    remaining_weight_g: float
    purchase_price: float
    cost_per_gram: float
    created_at: datetime


# --- ConsumableItem ---
class ConsumableCreate(BaseModel):
    name: str = Field(min_length=1)
    unit_cost: float = Field(ge=0)
    quantity_in_stock: int = Field(default=0, ge=0)


class ConsumableRead(BaseModel):
    id: int
    name: str
    unit_cost: float
    quantity_in_stock: int


# --- PrintJob ---
class PrintJobCreate(BaseModel):
    title: str = Field(min_length=1)
    category: str = "general"
    status: str = "completed"  # completed, failed, sold
    machine_id: Optional[int] = None
    spool_id: Optional[int] = None
    grams_used: float = Field(ge=0)
    duration_minutes: float = Field(ge=0)
    consumable_id: Optional[int] = None
    consumable_qty: int = Field(default=0, ge=0)


class PrintJobRead(BaseModel):
    id: int
    title: str
    category: str
    status: str
    machine_id: Optional[int]
    spool_id: Optional[int]
    grams_used: float
    duration_minutes: float
    consumable_id: Optional[int]
    consumable_qty: int
    production_cost: float
    created_at: datetime


# --- Sale ---
class SaleCreate(BaseModel):
    print_job_id: int
    channel: str = "direct"
    sale_price: float = Field(ge=0)
    fees_and_shipping: float = Field(default=0.0, ge=0)


class SaleRead(BaseModel):
    id: int
    print_job_id: int
    channel: str
    sale_price: float
    fees_and_shipping: float
    production_cost: float
    net_profit: float
    sold_at: datetime
    
    # --- Invoices ---
class InvoiceParseTextRequest(BaseModel):
    supplier: str = Field(min_length=1)
    raw_text: str = Field(min_length=1)
    filename: Optional[str] = None


class InvoiceLineRead(BaseModel):
    id: int
    invoice_id: int
    description: str
    item_type: str
    weight_grams: Optional[float]
    quantity: int
    line_total: float
    brand: str
    material: str
    color: str


class InvoiceRead(BaseModel):
    id: int
    supplier: str
    filename: Optional[str]
    status: str
    total_amount: float
    created_at: datetime
    lines: list[InvoiceLineRead] = []
    
    # --- Auth & Users ---
class UserRegister(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6, max_length=128)
    role: str = Field(default="client")  # "admin" ou "client"


class UserLogin(BaseModel):
    username: str
    password: str


class UserRead(BaseModel):
    id: int
    username: str
    role: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str


class ClientCatalogItem(BaseModel):
    id: int
    title: str
    category: str
    status: str
    material: Optional[str] = None
    color: Optional[str] = None