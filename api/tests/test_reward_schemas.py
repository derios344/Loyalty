import pytest
from pydantic import ValidationError

from app.schemas import RewardCreate, RewardUpdate


def test_reward_requires_positive_cost():
    with pytest.raises(ValidationError):
        RewardCreate(name="Café gratis", cost_points=0)


def test_reward_requires_a_name():
    with pytest.raises(ValidationError):
        RewardCreate(name="", cost_points=50)


def test_update_is_partial():
    data = RewardUpdate(active=False)
    assert data.model_dump(exclude_unset=True) == {"active": False}