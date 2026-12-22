from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_merchant
from app.models import Merchant, Reward
from app.schemas import RewardCreate, RewardOut, RewardUpdate

router = APIRouter(prefix="/rewards", tags=["rewards"])


def _get_reward(db: Session, merchant: Merchant, reward_id: int) -> Reward:
    reward = db.get(Reward, reward_id)
    if reward is None or reward.merchant_id != merchant.id:
        raise HTTPException(status_code=404, detail="Reward not found")
    return reward


@router.post("", response_model=RewardOut, status_code=201)
def create_reward(
    data: RewardCreate,
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(get_current_merchant),
):
    reward = Reward(**data.model_dump(), merchant_id=merchant.id)
    db.add(reward)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A reward with that name already exists")
    db.refresh(reward)
    return reward


@router.get("", response_model=list[RewardOut])
def list_rewards(
    include_inactive: bool = False,
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(get_current_merchant),
):
    query = select(Reward).where(Reward.merchant_id == merchant.id)
    if not include_inactive:
        query = query.where(Reward.active.is_(True))
    return db.scalars(query.order_by(Reward.cost_points, Reward.id)).all()


@router.get("/{reward_id}", response_model=RewardOut)
def get_reward(
    reward_id: int,
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(get_current_merchant),
):
    return _get_reward(db, merchant, reward_id)


@router.patch("/{reward_id}", response_model=RewardOut)
def update_reward(
    reward_id: int,
    data: RewardUpdate,
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(get_current_merchant),
):
    reward = _get_reward(db, merchant, reward_id)
    # Solo se aplican los campos enviados; un null explícito solo vale para description.
    changes = {
        key: value
        for key, value in data.model_dump(exclude_unset=True).items()
        if key == "description" or value is not None
    }
    for key, value in changes.items():
        setattr(reward, key, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A reward with that name already exists")
    db.refresh(reward)
    return reward