import os
import random
from decimal import Decimal
from typing import List

from main import (
    Appliance,
    Base,
    CreditPlan,
    SessionLocal,
    calculate_payments,
    quantize_money,
    engine,
)

BRANDS = [
    "Mabe",
    "Haceb",
    "Samsung",
    "LG",
    "Whirlpool",
    "Electrolux",
    "Challenger",
]

CATEGORIES = [
    "Nevera",
    "Congelador",
    "Lavadora",
    "Secadora",
    "Horno",
    "Microondas",
]

NAMES = [
    "Linea A",
    "Linea B",
    "Linea C",
    "Serie Eco",
    "Serie Pro",
    "Serie Max",
]

TERM_OPTIONS = [6, 12, 18, 24, 36]
INTEREST_OPTIONS = [Decimal("1.20"), Decimal("1.60"), Decimal("2.00"), Decimal("2.50")]


def build_appliance(index: int) -> Appliance:
    sku = f"NF-{index:05d}-{random.randint(1000, 9999)}"
    name = f"{random.choice(NAMES)} {random.choice(['No Frost', 'Inverter', 'Eco'])}"
    brand = random.choice(BRANDS)
    category = random.choice(CATEGORIES)
    price = quantize_money(Decimal(random.randint(800000, 6000000)))
    currency = "COP"
    stock = random.randint(1, 50)

    return Appliance(
        sku=sku,
        name=name,
        brand=brand,
        category=category,
        price=price,
        currency=currency,
        stock=stock,
    )


def build_credit_plans(appliance: Appliance) -> List[CreditPlan]:
    plans: List[CreditPlan] = []
    plan_count = random.randint(1, 3)

    for _ in range(plan_count):
        term = random.choice(TERM_OPTIONS)
        interest = random.choice(INTEREST_OPTIONS)
        down_payment = quantize_money(Decimal(random.randint(100000, 1200000)))

        if down_payment > appliance.price:
            down_payment = quantize_money(Decimal(appliance.price) * Decimal("0.2"))

        monthly, total = calculate_payments(
            Decimal(appliance.price), down_payment, interest, term
        )

        plans.append(
            CreditPlan(
                appliance_id=appliance.id,
                term_months=term,
                interest_rate=interest,
                down_payment=down_payment,
                monthly_payment=monthly,
                total_payment=total,
            )
        )

    return plans


def seed_database(target_count: int = 10000, batch_size: int = 500) -> None:
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()

    try:
        if os.getenv("SEED_TRUNCATE", "false").lower() == "true":
            session.query(CreditPlan).delete()
            session.query(Appliance).delete()
            session.commit()

        created = 0
        while created < target_count:
            batch_size = min(batch_size, target_count - created)
            appliances = [build_appliance(created + i + 1) for i in range(batch_size)]
            session.add_all(appliances)
            session.flush()

            plans: List[CreditPlan] = []
            for appliance in appliances:
                plans.extend(build_credit_plans(appliance))

            session.add_all(plans)
            session.commit()
            created += batch_size
            print(f"Inserted {created}/{target_count} appliances")
    finally:
        session.close()


if __name__ == "__main__":
    target = int(os.getenv("SEED_COUNT", "10000"))
    seed_database(target_count=target)
