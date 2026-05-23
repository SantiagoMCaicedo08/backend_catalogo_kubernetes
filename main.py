import os
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, Field, condecimal
from sqlalchemy import Column, DateTime, ForeignKey, Integer, Numeric, String, create_engine
from sqlalchemy.orm import Session, declarative_base, relationship, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    DB_USER = os.getenv("POSTGRES_USER", "postgres")
    DB_PASSWORD = os.getenv("POSTGRES_PASSWORD", "postgres")
    DB_HOST = os.getenv("POSTGRES_HOST", "localhost")
    DB_PORT = os.getenv("POSTGRES_PORT", "5432")
    DB_NAME = os.getenv("POSTGRES_DB", "appliances")
    DATABASE_URL = (
        f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


class Appliance(Base):
    __tablename__ = "appliances"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(32), unique=True, index=True, nullable=False)
    name = Column(String(120), nullable=False)
    brand = Column(String(80), nullable=False)
    category = Column(String(80), nullable=False)
    price = Column(Numeric(12, 2), nullable=False)
    currency = Column(String(3), nullable=False, default="COP")
    stock = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    credit_plans = relationship(
        "CreditPlan", back_populates="appliance", cascade="all, delete-orphan"
    )


class CreditPlan(Base):
    __tablename__ = "credit_plans"

    id = Column(Integer, primary_key=True, index=True)
    appliance_id = Column(
        Integer, ForeignKey("appliances.id"), nullable=False, index=True
    )
    term_months = Column(Integer, nullable=False)
    interest_rate = Column(Numeric(5, 2), nullable=False)
    down_payment = Column(Numeric(12, 2), nullable=False)
    monthly_payment = Column(Numeric(12, 2), nullable=False)
    total_payment = Column(Numeric(12, 2), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    appliance = relationship("Appliance", back_populates="credit_plans")


Money = condecimal(max_digits=12, decimal_places=2)


class ApplianceBase(BaseModel):
    sku: str = Field(..., max_length=32)
    name: str = Field(..., max_length=120)
    brand: str = Field(..., max_length=80)
    category: str = Field(..., max_length=80)
    price: Money
    currency: str = Field("COP", max_length=3)
    stock: int = Field(0, ge=0)


class ApplianceCreate(ApplianceBase):
    pass


class ApplianceUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=120)
    brand: Optional[str] = Field(None, max_length=80)
    category: Optional[str] = Field(None, max_length=80)
    price: Optional[Money] = None
    currency: Optional[str] = Field(None, max_length=3)
    stock: Optional[int] = Field(None, ge=0)


class ApplianceOut(ApplianceBase):
    id: int
    created_at: datetime

    class Config:
        orm_mode = True
        json_encoders = {Decimal: lambda v: float(v)}


class CreditPlanBase(BaseModel):
    term_months: int = Field(..., ge=1, le=120)
    interest_rate: condecimal(max_digits=5, decimal_places=2, ge=Decimal(0))
    down_payment: condecimal(max_digits=12, decimal_places=2, ge=Decimal(0))


class CreditPlanCreate(CreditPlanBase):
    pass


class CreditPlanUpdate(BaseModel):
    term_months: Optional[int] = Field(None, ge=1, le=120)
    interest_rate: Optional[condecimal(max_digits=5, decimal_places=2, ge=Decimal(0))] = None
    down_payment: Optional[condecimal(max_digits=12, decimal_places=2, ge=Decimal(0))] = None


class CreditPlanOut(CreditPlanBase):
    id: int
    appliance_id: int
    monthly_payment: Money
    total_payment: Money
    created_at: datetime

    class Config:
        orm_mode = True
        json_encoders = {Decimal: lambda v: float(v)}


class ApplianceDetail(ApplianceOut):
    credit_plans: List[CreditPlanOut] = []


app = FastAPI(
    title="Catalogo Financiero de Neveras y Electrodomesticos",
    version="1.0.0",
)


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def quantize_money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_payments(
    price: Decimal, down_payment: Decimal, interest_rate: Decimal, term_months: int
) -> tuple[Decimal, Decimal]:
    if term_months <= 0:
        raise ValueError("term_months must be positive")

    principal = price - down_payment
    if principal < 0:
        raise ValueError("down_payment cannot exceed price")

    rate = interest_rate / Decimal("100")
    term_years = Decimal(term_months) / Decimal(12)
    total = principal * (Decimal("1") + rate * term_years)
    monthly = total / Decimal(term_months)
    return quantize_money(monthly), quantize_money(total)


@app.get("/health")
def health_check() -> dict:
    return {"status": "ok"}


@app.post("/appliances", response_model=ApplianceOut, status_code=status.HTTP_201_CREATED)
def create_appliance(payload: ApplianceCreate, db: Session = Depends(get_db)) -> Appliance:
    existing = db.query(Appliance).filter(Appliance.sku == payload.sku).first()
    if existing:
        raise HTTPException(status_code=409, detail="SKU already exists")

    appliance = Appliance(**payload.dict())
    db.add(appliance)
    db.commit()
    db.refresh(appliance)
    return appliance


@app.get("/appliances", response_model=List[ApplianceOut])
def list_appliances(
    skip: int = 0, limit: int = 100, db: Session = Depends(get_db)
) -> List[Appliance]:
    return db.query(Appliance).offset(skip).limit(limit).all()


@app.get("/appliances/{appliance_id}", response_model=ApplianceDetail)
def get_appliance(appliance_id: int, db: Session = Depends(get_db)) -> Appliance:
    appliance = db.query(Appliance).filter(Appliance.id == appliance_id).first()
    if not appliance:
        raise HTTPException(status_code=404, detail="Appliance not found")
    return appliance


@app.put("/appliances/{appliance_id}", response_model=ApplianceOut)
def update_appliance(
    appliance_id: int, payload: ApplianceUpdate, db: Session = Depends(get_db)
) -> Appliance:
    appliance = db.query(Appliance).filter(Appliance.id == appliance_id).first()
    if not appliance:
        raise HTTPException(status_code=404, detail="Appliance not found")

    updates = payload.dict(exclude_unset=True)
    for key, value in updates.items():
        setattr(appliance, key, value)

    db.commit()
    db.refresh(appliance)
    return appliance


@app.delete("/appliances/{appliance_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_appliance(appliance_id: int, db: Session = Depends(get_db)) -> None:
    appliance = db.query(Appliance).filter(Appliance.id == appliance_id).first()
    if not appliance:
        raise HTTPException(status_code=404, detail="Appliance not found")

    db.delete(appliance)
    db.commit()
    return None


@app.post(
    "/appliances/{appliance_id}/plans",
    response_model=CreditPlanOut,
    status_code=status.HTTP_201_CREATED,
)
def create_credit_plan(
    appliance_id: int, payload: CreditPlanCreate, db: Session = Depends(get_db)
) -> CreditPlan:
    appliance = db.query(Appliance).filter(Appliance.id == appliance_id).first()
    if not appliance:
        raise HTTPException(status_code=404, detail="Appliance not found")

    try:
        monthly, total = calculate_payments(
            Decimal(appliance.price),
            Decimal(payload.down_payment),
            Decimal(payload.interest_rate),
            payload.term_months,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    plan = CreditPlan(
        appliance_id=appliance_id,
        term_months=payload.term_months,
        interest_rate=payload.interest_rate,
        down_payment=payload.down_payment,
        monthly_payment=monthly,
        total_payment=total,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


@app.get("/appliances/{appliance_id}/plans", response_model=List[CreditPlanOut])
def list_credit_plans(
    appliance_id: int, db: Session = Depends(get_db)
) -> List[CreditPlan]:
    return (
        db.query(CreditPlan)
        .filter(CreditPlan.appliance_id == appliance_id)
        .order_by(CreditPlan.id)
        .all()
    )


@app.get("/plans/{plan_id}", response_model=CreditPlanOut)
def get_credit_plan(plan_id: int, db: Session = Depends(get_db)) -> CreditPlan:
    plan = db.query(CreditPlan).filter(CreditPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Credit plan not found")
    return plan


@app.put("/plans/{plan_id}", response_model=CreditPlanOut)
def update_credit_plan(
    plan_id: int, payload: CreditPlanUpdate, db: Session = Depends(get_db)
) -> CreditPlan:
    plan = db.query(CreditPlan).filter(CreditPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Credit plan not found")

    term_months = payload.term_months if payload.term_months is not None else plan.term_months
    interest_rate = (
        payload.interest_rate if payload.interest_rate is not None else plan.interest_rate
    )
    down_payment = payload.down_payment if payload.down_payment is not None else plan.down_payment

    try:
        monthly, total = calculate_payments(
            Decimal(plan.appliance.price),
            Decimal(down_payment),
            Decimal(interest_rate),
            term_months,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    plan.term_months = term_months
    plan.interest_rate = interest_rate
    plan.down_payment = down_payment
    plan.monthly_payment = monthly
    plan.total_payment = total

    db.commit()
    db.refresh(plan)
    return plan


@app.delete("/plans/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_credit_plan(plan_id: int, db: Session = Depends(get_db)) -> None:
    plan = db.query(CreditPlan).filter(CreditPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Credit plan not found")

    db.delete(plan)
    db.commit()
    return None
