from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Customer, Merchant, PointTransaction, Reward

from app import engine, ledger
from app.database import get_db
from app.deps import get_current_merchant
from app.models import Customer, Merchant, PointTransaction
from app.schemas import (
    LedgerEntryOut,
    PurchaseCreate,
    RedeemCreate,
    TransactionOut,
)

router = APIRouter(prefix="/customers", tags=["points"])


def _get_customer(db: Session, merchant: Merchant, customer_id: int) -> Customer:
    customer = db.get(Customer, customer_id)
    if customer is None or customer.merchant_id != merchant.id:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer


def _rejected(exc: engine.EngineRejected) -> HTTPException:
    status = 409 if exc.status_code == 409 else 422
    return HTTPException(status_code=status, detail=exc.message)


def _unavailable() -> HTTPException:
    return HTTPException(status_code=503, detail="Points engine unavailable")


@router.post("/{customer_id}/purchases", response_model=LedgerEntryOut, status_code=201)
def register_purchase(
    customer_id: int,
    data: PurchaseCreate,
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(get_current_merchant),
):
    customer = _get_customer(db, merchant, customer_id)
    try:
        transaction = ledger.record_purchase(
            db, customer, data.amount_cents, merchant.cents_per_point
        )
    except engine.EngineUnavailable:
        raise _unavailable()
    except engine.EngineRejected as exc:
        raise _rejected(exc)
    return LedgerEntryOut(
        transaction=TransactionOut.model_validate(transaction),
        balance=ledger.get_balance(db, customer_id),
    )


@router.post("/{customer_id}/redeem", response_model=LedgerEntryOut, status_code=201)
def redeem(
    customer_id: int,
    data: RedeemCreate,
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(get_current_merchant),
):
    try:
        transaction = ledger.redeem_points(
            db, merchant.id, customer_id, data.points, data.reason
        )
    except ledger.CustomerNotFound:
        raise HTTPException(status_code=404, detail="Customer not found")
    except engine.EngineUnavailable:
        raise _unavailable()
    except engine.EngineRejected as exc:
        raise _rejected(exc)
    return LedgerEntryOut(
        transaction=TransactionOut.model_validate(transaction),
        balance=ledger.get_balance(db, customer_id),
    )


@router.get("/{customer_id}/transactions", response_model=list[TransactionOut])
def list_transactions(
    customer_id: int,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(get_current_merchant),
):
    _get_customer(db, merchant, customer_id)
    return db.scalars(
        select(PointTransaction)
        .where(PointTransaction.customer_id == customer_id)
        .order_by(PointTransaction.id.desc())
        .limit(limit)
    ).all()

@router.post(
    "/{customer_id}/rewards/{reward_id}/redeem",
    response_model=LedgerEntryOut,
    status_code=201,
)
def redeem_reward(
    customer_id: int,
    reward_id: int,
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(get_current_merchant),
):
    reward = db.get(Reward, reward_id)
    if reward is None or reward.merchant_id != merchant.id:
        raise HTTPException(status_code=404, detail="Reward not found")
    if not reward.active:
        raise HTTPException(status_code=409, detail="Reward is not available")

    try:
        transaction = ledger.redeem_points(
            db,
            merchant.id,
            customer_id,
            reward.cost_points,
            f"Reward: {reward.name}",
            reward_id=reward.id,
        )
    except ledger.CustomerNotFound:
        raise HTTPException(status_code=404, detail="Customer not found")
    except engine.EngineUnavailable:
        raise _unavailable()
    except engine.EngineRejected as exc:
        raise _rejected(exc)
    return LedgerEntryOut(
        transaction=TransactionOut.model_validate(transaction),
        balance=ledger.get_balance(db, customer_id),
    )