from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class MerchantCreate(BaseModel):
    name: str
    email: EmailStr
    password: str = Field(min_length=8)


class MerchantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class CustomerCreate(BaseModel):
    name: str
    email: EmailStr | None = None
    phone: str | None = None


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str | None
    phone: str | None
    created_at: datetime
    balance: int = 0

class ProgramOut(BaseModel):
    cents_per_point: int


class ProgramUpdate(BaseModel):
    cents_per_point: int = Field(gt=0)


class PurchaseCreate(BaseModel):
    amount_cents: int = Field(gt=0)


class RedeemCreate(BaseModel):
    points: int = Field(gt=0)
    reason: str = Field(default="Redemption", max_length=255)


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    points: int
    reason: str
    reward_id: int | None = None
    created_at: datetime


class LedgerEntryOut(BaseModel):
    transaction: TransactionOut
    balance: int

class RewardCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=255)
    cost_points: int = Field(gt=0)


class RewardUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=255)
    cost_points: int | None = Field(default=None, gt=0)
    active: bool | None = None


class RewardOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    cost_points: int
    active: bool
    created_at: datetime

class RegistrationStatus(BaseModel):
    open: bool