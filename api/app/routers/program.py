from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_merchant
from app.models import Merchant
from app.schemas import ProgramOut, ProgramUpdate

router = APIRouter(prefix="/program", tags=["program"])


@router.get("", response_model=ProgramOut)
def get_program(merchant: Merchant = Depends(get_current_merchant)):
    return ProgramOut(cents_per_point=merchant.cents_per_point)


@router.put("", response_model=ProgramOut)
def update_program(
    data: ProgramUpdate,
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(get_current_merchant),
):
    merchant.cents_per_point = data.cents_per_point
    db.commit()
    return ProgramOut(cents_per_point=merchant.cents_per_point)