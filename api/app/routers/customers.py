from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_merchant
from app.models import Customer, Merchant, PointTransaction
from app.schemas import CustomerCreate, CustomerOut

router = APIRouter(prefix="/customers", tags=["customers"])


def get_balance(db: Session, customer_id: int) -> int:
    total = db.scalar(
        select(func.coalesce(func.sum(PointTransaction.points), 0)).where(
            PointTransaction.customer_id == customer_id
        )
    )
    return int(total)


@router.post("", response_model=CustomerOut, status_code=201)
def create_customer(
    data: CustomerCreate,
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(get_current_merchant),
):
    customer = Customer(**data.model_dump(), merchant_id=merchant.id)
    db.add(customer)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email already registered")
    db.refresh(customer)
    return CustomerOut.model_validate(customer)


@router.get("", response_model=list[CustomerOut])
def list_customers(
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(get_current_merchant),
):
    customers = db.scalars(
        select(Customer).where(Customer.merchant_id == merchant.id).order_by(Customer.id)
    ).all()
    return [
        CustomerOut.model_validate(c).model_copy(update={"balance": get_balance(db, c.id)})
        for c in customers
    ]


@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(get_current_merchant),
):
    customer = db.get(Customer, customer_id)
    if customer is None or customer.merchant_id != merchant.id:
        raise HTTPException(status_code=404, detail="Customer not found")
    return CustomerOut.model_validate(customer).model_copy(
        update={"balance": get_balance(db, customer_id)}
    )