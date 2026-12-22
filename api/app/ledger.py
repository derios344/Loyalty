from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import engine
from app.models import Customer, PointTransaction


class CustomerNotFound(Exception):
    pass


def get_balance(db: Session, customer_id: int) -> int:
    total = db.scalar(
        select(func.coalesce(func.sum(PointTransaction.points), 0)).where(
            PointTransaction.customer_id == customer_id
        )
    )
    return int(total)


def _format_money(amount_cents: int) -> str:
    units, cents = divmod(amount_cents, 100)
    return f"{units}.{cents:02d}"


def record_purchase(
    db: Session, customer: Customer, amount_cents: int, cents_per_point: int
) -> PointTransaction:
    points = engine.calculate_points(amount_cents, cents_per_point)
    transaction = PointTransaction(
        customer_id=customer.id,
        points=points,
        reason=f"Purchase of ${_format_money(amount_cents)}",
    )
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction


def redeem_points(
    db: Session,
    merchant_id: int,
    customer_id: int,
    cost: int,
    reason: str,
    reward_id: int | None = None,
) -> PointTransaction:
    try:
        # Bloquea la fila del cliente: otro canje del mismo cliente espera acá
        # hasta que este termine (commit o rollback).
        customer = db.scalar(
            select(Customer)
            .where(Customer.id == customer_id, Customer.merchant_id == merchant_id)
            .with_for_update()
        )
        if customer is None:
            raise CustomerNotFound()

        balance = get_balance(db, customer.id)
        engine.validate_redeem(balance, cost)  # lanza si el saldo no alcanza

        transaction = PointTransaction(
            customer_id=customer.id, points=-cost, reason=reason, reward_id=reward_id
        )
        db.add(transaction)
        db.commit()
    except Exception:
        db.rollback()  # libera el bloqueo
        raise

    db.refresh(transaction)
    return transaction